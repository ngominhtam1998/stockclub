#!/usr/bin/env python3
"""
StockClub — 90-Second 1080p 30fps Broadcast Demo Video Generator
For Base Builder Quest: Stocks Maxxing Season (Track 1: Meme and Community Economies,
$10,000 Base USDC + $51,000 Launchpad Partner Pools = $61,000 total)

100% FREE local tools ($0.00 API cost):
  1. Loads live Base Mainnet B20 community telemetry (web/data/community_feed.json) and verified
     Base Sepolia proof ledger (web/data/sepolia_proof.json).
  2. Captures 7 crisp real 1920x1080 DPR 2 interactive views of https://ngominhtam1998.github.io/stockclub/
     via native headless Chrome DevTools Protocol (CDP) over aiohttp:
       - View 1 (web_hero): Hero + 435 B20 KPIs + Live Base Sepolia StockGiftCardNFT.tokenURI(1) card
       - View 2 (web_studio_live): Giftable Card Studio — $SPCXc Orbit Club Foil + 2:1 Split Live SVG Preview
       - View 3 (web_studio_stub): Giftable Card Studio — $SNDKc 8.00x Split Survivor Redeemed Soulbound Stub
       - View 4 (web_clubs): 4 Live Sepolia Holder Clubs + Anti-Whale Capped Sqrt Voting Proof (30,000 > 25,000)
       - View 5 (web_feed): Live Base Mainnet B20 Community Feed (435 B20, 14 Chainlink NAVs, 13 multipliers)
       - View 6 (web_split_sim): Split-Fairness Tier Simulator (40 raw $ANTc @ 8:1 split -> $3,865.60 Whale Invariant)
       - View 7 (web_sepolia_proof): Live Base Sepolia Proof Explorer AFTER clicking "Re-Fetch Live from sepolia.base.org"
         showing green LIVE RPC VERIFIED banner + 3 real on-chain Base64 SVG tokenURI() cards + 0xda7925d6 revert!
  3. Synthesizes broadcast voiceover via FREE Microsoft Edge TTS (en-US-BrianMultilingualNeural),
     audits every beat with local faster-whisper ASR, mixes a shimmering Base Collectible Club synth pad,
     and masters via 2-pass linear FFmpeg loudnorm (-14.0 LUFS, TP <= -1.0 dBFS).
  4. Renders deterministic 1920x1080 @ 30fps H.264 High (yuv420p bt709) + AAC 48kHz stereo MP4 (+faststart).
  5. Runs Gate 3 QA: ffprobe sync (<= 0.05s), ebur128 (-14.0 +/- 0.5 LUFS, TP <= -1.0 dBFS),
     filesize < 40 MB, true encoded Frame 0 (qa/frame0_real_encoded.jpg), and 3x3 contact sheet (qa/contact_sheet.jpg).

Usage:
  python demo_video/build_demo_video.py           # Full build + Gate 3 QA
  python demo_video/build_demo_video.py --preview # Capture + audio + 9 preview PNGs only
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import html
import json
import math
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

import aiohttp
import edge_tts
import numpy as np

DEMO_DIR = Path(__file__).resolve().parent
REPO_ROOT = DEMO_DIR.parent
FEED_JSON = REPO_ROOT / "web" / "data" / "community_feed.json"
SEPOLIA_PROOF_JSON = REPO_ROOT / "web" / "data" / "sepolia_proof.json"

BUILD_DIR = DEMO_DIR / "build"
CAP_DIR = BUILD_DIR / "captures"
AUDIO_DIR = BUILD_DIR / "audio"
QA_DIR = DEMO_DIR / "qa"
OUT_MP4 = DEMO_DIR / "stockclub_demo_90s.mp4"

LIVE_WEB_URL = "https://ngominhtam1998.github.io/stockclub/"
GITHUB_URL = "https://github.com/ngominhtam1998/stockclub"
GIFT_NFT_ADDR = "0x26c234c34282d1247e035eef476be32e5c686855"
GIFT_SCAN_SHORT = "sepolia.basescan.org/address/0x26c234c3...686855"

VOICE = "en-US-BrianMultilingualNeural"
VOICE_RATE = "+14%"
FPS = 30


def find_browser() -> str:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chrome") or "",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise RuntimeError("No Chromium/Chrome/Edge executable found. Set CHROME_BIN env var.")


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def load_project_data() -> dict[str, Any]:
    feed = json.loads(FEED_JSON.read_text(encoding="utf-8"))
    proof = json.loads(SEPOLIA_PROOF_JSON.read_text(encoding="utf-8"))
    return {"feed": feed, "proof": proof}


class CDPBrowser:
    """Minimal pure-Python Chrome DevTools Protocol driver over aiohttp WebSocket."""

    def __init__(self, width: int = 1920, height: int = 1080):
        self.width = width
        self.height = height
        self.proc: subprocess.Popen[bytes] | None = None
        self.tmp_dir: str | None = None
        self.session: aiohttp.ClientSession | None = None
        self.ws: aiohttp.ClientWebSocketResponse | None = None
        self._msg_id = 0

    async def __aenter__(self) -> "CDPBrowser":
        chrome = find_browser()
        port = free_port()
        self.tmp_dir = tempfile.mkdtemp(prefix="stockclub_cdp_")
        cmd = [
            chrome,
            "--headless=new",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-gpu-vsync",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            f"--window-size={self.width},{self.height}",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={self.tmp_dir}",
            "about:blank",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.session = aiohttp.ClientSession()

        ws_url = None
        deadline = time.time() + 20.0
        while time.time() < deadline:
            try:
                async with self.session.get(
                    f"http://127.0.0.1:{port}/json/list", timeout=aiohttp.ClientTimeout(total=2)
                ) as r:
                    targets = await r.json()
                    for t in targets:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
            except Exception:
                await asyncio.sleep(0.25)

        if not ws_url:
            raise RuntimeError("Failed to attach to headless Chrome CDP endpoint.")

        self.ws = await self.session.ws_connect(ws_url, max_msg_size=96 * 1024 * 1024)
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        await self.set_viewport(self.width, self.height, 1.0)
        return self

    async def __aexit__(self, *exc: Any) -> None:
        try:
            if self.ws:
                await self.ws.close()
        except Exception:
            pass
        try:
            if self.session:
                await self.session.close()
        except Exception:
            pass
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        if self.tmp_dir:
            shutil.rmtree(self.tmp_dir, ignore_errors=True)

    async def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.ws is not None
        self._msg_id += 1
        cid = self._msg_id
        payload: dict[str, Any] = {"id": cid, "method": method}
        if params:
            payload["params"] = params
        await self.ws.send_json(payload)
        while True:
            msg = await self.ws.receive()
            if msg.type == aiohttp.WSMsgType.TEXT:
                data = json.loads(msg.data)
                if data.get("id") == cid:
                    if "error" in data:
                        raise RuntimeError(f"CDP error on {method}: {data['error']}")
                    return data.get("result", {})
            elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                raise RuntimeError(f"CDP WebSocket closed unexpectedly during {method}")

    async def set_viewport(self, w: int, h: int, dpr: float = 1.0) -> None:
        await self.send(
            "Emulation.setDeviceMetricsOverride",
            {"width": w, "height": h, "deviceScaleFactor": dpr, "mobile": False},
        )

    async def navigate(self, url: str, wait_sec: float = 2.0) -> None:
        await self.send("Page.navigate", {"url": url})
        for _ in range(80):
            res = await self.eval_js("document.readyState")
            if res == "complete":
                break
            await asyncio.sleep(0.15)
        await asyncio.sleep(wait_sec)

    async def eval_js(self, expr: str, await_promise: bool = False) -> Any:
        res = await self.send(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": await_promise},
        )
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS exception: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    async def screenshot_bytes(self, fmt: str = "png", quality: int = 92) -> bytes:
        params: dict[str, Any] = {"format": fmt, "fromSurface": True}
        if fmt == "jpeg":
            params["quality"] = quality
        res = await self.send("Page.captureScreenshot", params)
        return base64.b64decode(res["data"])


async def capture_live_webapp() -> dict[str, Path]:
    """Capture 7 crisp real 1920x1080 DPR 2 interactive views of https://ngominhtam1998.github.io/stockclub/."""
    CAP_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "web_hero": CAP_DIR / "web_hero.png",
        "web_studio_live": CAP_DIR / "web_studio_live.png",
        "web_studio_stub": CAP_DIR / "web_studio_stub.png",
        "web_clubs": CAP_DIR / "web_clubs.png",
        "web_feed": CAP_DIR / "web_feed.png",
        "web_split_sim": CAP_DIR / "web_split_sim.png",
        "web_sepolia_proof": CAP_DIR / "web_sepolia_proof.png",
    }

    print(f"[capture] Opening live StockClub web app (1920x1080 @ DPR 2): {LIVE_WEB_URL}", flush=True)
    async with CDPBrowser(1920, 1080) as br:
        await br.set_viewport(1920, 1080, 2.0)
        await br.navigate(LIVE_WEB_URL, wait_sec=2.5)
        await br.eval_js("document.fonts.ready", await_promise=True)

        # Widen desktop container gently for crisp full-bleed 1920x1080 broadcast readability
        await br.eval_js("""
            (() => {
              const st = document.createElement('style');
              st.textContent = `
                html { font-size: 18px !important; scroll-behavior: auto !important; }
                .container { width: min(1760px, calc(100% - 2.4rem)) !important; }
                .compliance-bar { padding: 0.42rem 0 !important; font-size: 0.78rem !important; }
                .nav-inner { padding: 0.62rem 0 !important; }
                .hero { padding: 2.1rem 0 2.0rem !important; }
                .section { padding: 1.9rem 0 !important; }
                .section-head { margin-bottom: 1.05rem !important; }
                .panel { padding: 1.05rem 1.2rem !important; }
                .mb-24 { margin-bottom: 0.95rem !important; }
                .field-group { margin-bottom: 0.72rem !important; }
                .studio-holo { margin-bottom: 0.7rem !important; }
                .preview-metrics { margin-bottom: 0.7rem !important; }
                .club-cards-grid { gap: 0.72rem !important; }
                .club-card { padding: 0.65rem 0.85rem !important; }
                .club-stats { gap: 0.35rem 0.6rem !important; margin-top: 0.45rem !important; }
                .club-tagline { margin: 0.15rem 0 0.35rem !important; font-size: 0.78rem !important; }
                #clubs .section-head { margin-bottom: 0.65rem !important; }
                #clubs .section-head p { margin-top: 0.25rem !important; font-size: 0.86rem !important; }
                #clubs .panel { padding: 0.8rem 1.05rem !important; }
                #clubs .panel-head { margin-bottom: 0.55rem !important; }
                #clubs .panel-sub { margin: -0.15rem 0 0.55rem !important; font-size: 0.82rem !important; }
                #clubs .mb-24 { margin-bottom: 0.7rem !important; }
                #clubs .field-group { margin-bottom: 0.45rem !important; }
                #clubs .tug-verdict { margin: 0.38rem 0 0 !important; font-size: 0.82rem !important; }
                #clubs .tier-row { padding: 0.36rem 0.65rem !important; }
                #clubs .tier-row p { font-size: 0.76rem !important; margin: 0.08rem 0 0 !important; }
                #proof .section-head { margin-bottom: 0.65rem !important; }
                #proof .section-head p { margin-top: 0.22rem !important; font-size: 0.86rem !important; }
                .proof-cards-grid { gap: 0.85rem !important; margin-bottom: 0.72rem !important; }
                .proof-card-meta { margin-top: 0.38rem !important; font-size: 0.78rem !important; }
                .live-rpc-banner { padding: 0.55rem 0.9rem !important; margin-bottom: 0.68rem !important; font-size: 0.82rem !important; }
                #proof .panel { padding: 0.75rem 1.0rem !important; }
                #proof .panel-head { margin-bottom: 0.52rem !important; }
                .check-item, .contract-item { padding: 0.4rem 0.68rem !important; font-size: 0.77rem !important; }
                .check-list, .contract-list { gap: 0.4rem !important; }
              `;
              document.head.appendChild(st);
            })()
        """)

        # Wait until community_feed.json & sepolia_proof.json hydrate DOM
        for _ in range(40):
            ready = await br.eval_js("""
                (() => {
                  const s = document.getElementById('kpiTotalStocks')?.textContent || '';
                  const t = document.getElementById('kpiSepoliaTxs')?.textContent || '';
                  const heroSvg = document.querySelector('#heroLiveSvg svg');
                  const clubs = document.querySelectorAll('#sepoliaClubGrid .club-card').length;
                  const feedRows = document.querySelectorAll('#mainnetFeedBody tr').length;
                  const proofCards = document.querySelectorAll('#proofSvgCards svg').length;
                  return s.includes('435') && t.includes('34') && !!heroSvg && clubs >= 4 && feedRows >= 10 && proofCards >= 3;
                })()
            """)
            if ready:
                break
            await asyncio.sleep(0.3)
        await asyncio.sleep(0.5)

        async def scroll_to_el(selector: str, pad: int = 10) -> int:
            y = await br.eval_js(f"""
                (() => {{
                  const el = document.querySelector('{selector}');
                  const hdr = document.querySelector('.site-header');
                  if (!el) return 0;
                  return Math.max(0, Math.round(el.getBoundingClientRect().top + window.scrollY - (hdr ? hdr.offsetHeight : 64) - {pad}));
                }})()
            """)
            y_int = int(y or 0)
            await br.eval_js(f"window.scrollTo(0, {y_int})")
            await asyncio.sleep(0.4)
            return y_int

        # 1. Hero + Live KPIs + Live Base Sepolia tokenURI(1) Holographic Card
        await br.eval_js("window.scrollTo(0, 0)")
        await asyncio.sleep(0.35)
        files["web_hero"].write_bytes(await br.screenshot_bytes("png"))
        print(f"  captured {files['web_hero'].name} (scrollY=0)", flush=True)

        # 2. Giftable Stock Card Studio — $SPCXc Orbit Club Foil + 2:1 Split Live SVG Preview
        await br.eval_js("""
            (() => {
              const sel = document.getElementById('studioTicker');
              if (sel) { sel.value = 'SPCXc'; sel.dispatchEvent(new Event('change', { bubbles: true })); }
              const amtBtn = document.querySelector('#amountPresets .chip[data-amt="10"]');
              if (amtBtn) amtBtn.click();
              const edBtn = document.querySelector('#editionPicker .edition-btn[data-ed="2"]');
              if (edBtn) edBtn.click();
              const note = document.getElementById('studioNote');
              if (note) { note.value = 'Next stop Mars on Base!'; note.dispatchEvent(new Event('input', { bubbles: true })); }
              const sp2 = document.querySelector('#studioSplitToggle .seg-btn[data-split="2"]');
              if (sp2) sp2.click();
              const act = document.querySelector('#studioStatusToggle .seg-btn[data-redeemed="0"]');
              if (act) act.click();
            })()
        """)
        y_st = await scroll_to_el("#studio", 8)
        files["web_studio_live"].write_bytes(await br.screenshot_bytes("png"))
        st_live_info = await br.eval_js("""
            (() => ({
              tier: document.getElementById('studioTierPill')?.textContent,
              svgText: (document.getElementById('studioSvgSlot')?.textContent || '').slice(0, 110)
            }))()
        """)
        print(f"  captured {files['web_studio_live'].name} (scrollY={y_st}) | {st_live_info}", flush=True)

        # 3. Giftable Stock Card Studio — $SNDKc 8.00x Split Survivor Redeemed Soulbound Stub
        await br.eval_js("""
            (() => {
              const sel = document.getElementById('studioTicker');
              if (sel) { sel.value = 'SNDKc'; sel.dispatchEvent(new Event('change', { bubbles: true })); }
              const amtBtn = document.querySelector('#amountPresets .chip[data-amt="2.5"]');
              if (amtBtn) amtBtn.click();
              const edBtn = document.querySelector('#editionPicker .edition-btn[data-ed="1"]');
              if (edBtn) edBtn.click();
              const note = document.getElementById('studioNote');
              if (note) { note.value = '8x Split Survivor Stub!'; note.dispatchEvent(new Event('input', { bubbles: true })); }
              const sp1 = document.querySelector('#studioSplitToggle .seg-btn[data-split="1"]');
              if (sp1) sp1.click();
              const red = document.querySelector('#studioStatusToggle .seg-btn[data-redeemed="1"]');
              if (red) red.click();
            })()
        """)
        await scroll_to_el("#studio", 8)
        files["web_studio_stub"].write_bytes(await br.screenshot_bytes("png"))
        st_stub_info = await br.eval_js("""
            (() => ({
              tier: document.getElementById('studioTierPill')?.textContent,
              svgText: (document.getElementById('studioSvgSlot')?.textContent || '').slice(0, 120)
            }))()
        """)
        print(f"  captured {files['web_studio_stub'].name} | {st_stub_info}", flush=True)

        # 4. Holder Conviction Clubs (4 Live Sepolia Clubs) + Anti-Whale Capped Sqrt Voting Proof
        await br.eval_js("""
            (() => {
              const w = document.getElementById('simWhaleUsd');
              if (w) { w.value = '1000000'; w.dispatchEvent(new Event('input', { bubbles: true })); }
              const c = document.getElementById('simCommunityCount');
              if (c) { c.value = '30'; c.dispatchEvent(new Event('input', { bubbles: true })); }
            })()
        """)
        y_cl = await scroll_to_el("#clubs", 4)
        files["web_clubs"].write_bytes(await br.screenshot_bytes("png"))
        print(f"  captured {files['web_clubs'].name} (scrollY={y_cl})", flush=True)

        # 5. Live Base Mainnet B20 Community Ticker Feed Table (435 B20, 14 Chainlink NAVs, 13 multipliers)
        y_fd = await br.eval_js("""
            (() => {
              const el = document.getElementById('mainnetFeedBody')?.closest('.panel');
              const hdr = document.querySelector('.site-header');
              if (!el) return 0;
              return Math.max(0, Math.round(el.getBoundingClientRect().top + window.scrollY - (hdr ? hdr.offsetHeight : 64) - 14));
            })()
        """)
        await br.eval_js(f"window.scrollTo(0, {int(y_fd or 0)})")
        await asyncio.sleep(0.55)
        files["web_feed"].write_bytes(await br.screenshot_bytes("png"))
        print(f"  captured {files['web_feed'].name} (scrollY={y_fd})", flush=True)

        # 6. Split-Fairness Tier Simulator: 40 raw $ANTc @ 8:1 Split -> $3,865.60 Whale Invariant!
        await br.eval_js("""
            (() => {
              const sel = document.getElementById('simTicker');
              if (sel) { sel.value = 'ANTc'; sel.dispatchEvent(new Event('change', { bubbles: true })); }
              const qty = document.getElementById('simRawQty');
              if (qty) { qty.value = '40'; qty.dispatchEvent(new Event('input', { bubbles: true })); }
              const k8 = document.querySelector('#simFactorGroup .seg-btn[data-k="8"]');
              if (k8) k8.click();
            })()
        """)
        y_sim = await scroll_to_el("#simulator", 10)
        files["web_split_sim"].write_bytes(await br.screenshot_bytes("png"))
        sim_info = await br.eval_js("""
            (() => (document.getElementById('simCompareGrid')?.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 220))()
        """)
        print(f"  captured {files['web_split_sim'].name} (scrollY={y_sim}) | {sim_info}", flush=True)

        # 7. Live Base Sepolia Proof Explorer — CLICK "Re-Fetch Live from sepolia.base.org" & WAIT FOR LIVE RPC VERIFIED!
        y_prf = await scroll_to_el("#proof", 6)
        await br.eval_js("document.getElementById('btnLiveRpcVerify')?.click()")
        rpc_text = ""
        for _ in range(45):
            rpc_text = await br.eval_js("document.getElementById('liveRpcStatus')?.textContent || ''")
            if "LIVE RPC VERIFIED" in rpc_text and "0xda7925d6" in rpc_text.lower():
                break
            await asyncio.sleep(0.4)
        await asyncio.sleep(0.45)
        if "LIVE RPC VERIFIED" not in rpc_text:
            raise RuntimeError(f"Live RPC Verify button did not confirm LIVE RPC VERIFIED! Status: {rpc_text}")
        files["web_sepolia_proof"].write_bytes(await br.screenshot_bytes("png"))
        print(f"  captured {files['web_sepolia_proof'].name} (scrollY={y_prf}) | {rpc_text.strip()}", flush=True)

    return files


def build_narration_beats() -> list[dict[str, str]]:
    """6 crisp broadcast beats (~86-91s total) calibrated for en-US-BrianMultilingualNeural."""
    return [
        {
            "id": "beat1",
            "chapter": "01 · B20 Gifts",
            "tts": (
                "Meet Stock Club — turning Coinbase's Base B-twenty stocks into one-hundred-percent "
                "on-chain dynamic S-V-G gift cards and split-fair holder clubs, with zero token launch. "
                "Tracking four hundred thirty-five Base Mainnet stocks, fourteen Chainlink feeds, "
                "and thirteen multipliers like SanDisk eight-X and Santander one-point-zero-one-X."
            ),
        },
        {
            "id": "beat2",
            "chapter": "02 · Card Studio",
            "tts": (
                "In the Gift Card Studio, pick any B-twenty stock, choose a holographic foil, "
                "and add an on-chain note. Splits update shares live with zero I-P-F-S. "
                "Unwrapping returns exact shares with zero residual and creates a Soulbound Stub."
            ),
        },
        {
            "id": "beat3",
            "chapter": "03 · Holder Clubs",
            "tts": (
                "Holder Conviction Clubs rally Anthropic A-I Pioneers, Nvidia Compute Cartel, "
                "SpaceX Orbit Club, and SanDisk Eight-X Split Survivors. Capped square-root polls let thirty "
                "everyday hundred-dollar holders outvote a one-million-dollar whale. Our Split-Fairness Simulator "
                "proves an eight-to-one split keeps exact three thousand eight hundred sixty-five dollars and "
                "sixty cents at Whale tier, while naive apps cut value eighty-eight percent."
            ),
        },
        {
            "id": "beat4",
            "chapter": "04 · Live Sepolia",
            "tts": (
                "In the Sepolia Proof Explorer, clicking Re-Fetch queries Base Sepolia live, "
                "rendering three real on-chain base-sixty-four S-V-G cards: "
                "Card One auto-updated to twenty shares at two-X post-split, Card Three redeemed into a "
                "Soulbound Stub, and U.S. addresses revert with U.S. jurisdiction blocked."
            ),
        },
        {
            "id": "beat5",
            "chapter": "05 · Audits & TXs",
            "tts": (
                "Every invariant passes: thirty-four of thirty-four Foundry tests with zero warnings "
                "across one thousand six hundred stateful invariant calls, twelve of twelve Node parity "
                "tests, and thirty-four confirmed Base Sepolia transactions."
            ),
        },
        {
            "id": "beat6",
            "chapter": "06 · Launch Links",
            "tts": (
                "Built for Base Builder Quest, Stocks Maxxing Season, Track One: Meme and Community Economies. "
                "Try Stock Club live and verify every proof on screen."
            ),
        },
    ]


async def synthesize_voice(beats: list[dict[str, str]], run_asr: bool = True) -> dict[str, Any]:
    """Synthesize FREE Edge TTS narration, audit via faster-whisper, mix collectible club synth pad, 2-pass loudnorm."""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    for b in beats:
        mp3 = AUDIO_DIR / f"{b['id']}.mp3"
        ok = False
        for attempt in range(6):
            try:
                comm = edge_tts.Communicate(b["tts"], VOICE, rate=VOICE_RATE)
                with open(mp3, "wb") as f:
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            f.write(chunk["data"])
                if mp3.exists() and mp3.stat().st_size > 2000:
                    ok = True
                    break
            except Exception as exc:
                print(f"  [tts retry {attempt + 1}] {b['id']}: {exc}", flush=True)
                await asyncio.sleep(1.8 + attempt)
        if not ok:
            raise RuntimeError(f"Edge TTS failed on {b['id']}")
        dur = probe_duration(mp3)
        results.append({**b, "mp3": str(mp3), "duration": round(dur, 3), "asr": ""})
        print(f"  [tts] {b['id']}: {dur:.3f}s", flush=True)
        await asyncio.sleep(0.3)

    if run_asr:
        from faster_whisper import WhisperModel

        model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
        for r in results:
            pcm = subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", r["mp3"], "-ar", "16000", "-ac", "1", "-f", "f32le", "-"]
            )
            audio = np.frombuffer(pcm, dtype=np.float32)
            segs, _ = model.transcribe(audio, language="en")
            r["asr"] = " ".join(s.text.strip() for s in segs)
            print(f"  [asr] {r['id']}: {r['asr']}", flush=True)

    cur = 0.0
    scenes = []
    for i, r in enumerate(results):
        s_start = cur
        pre_pad = 0.18 if i == 0 else 0.26
        post_pad = 1.15 if i == len(results) - 1 else 0.36
        speech_start = round(s_start + pre_pad, 3)
        speech_end = round(speech_start + r["duration"], 3)
        s_end = round(speech_end + post_pad, 3)
        scenes.append(
            {
                "id": r["id"],
                "chapter": r["chapter"],
                "scene_start": round(s_start, 3),
                "speech_start": speech_start,
                "speech_end": speech_end,
                "scene_end": s_end,
                "speech_dur": r["duration"],
                "tts": r["tts"],
                "asr": r["asr"],
                "mp3": r["mp3"],
            }
        )
        cur = s_end

    total_frames = int(round(cur * FPS))
    total_dur = round(total_frames / FPS, 6)
    scenes[-1]["scene_end"] = total_dur

    print(f"[audio] Timeline total: {total_dur:.3f}s ({total_frames} frames @ {FPS}fps)", flush=True)
    for sc in scenes:
        print(f"  {sc['id']} ({sc['chapter']}): [{sc['scene_start']:.2f}s -> {sc['scene_end']:.2f}s]", flush=True)

    # Uplifting Holographic Consumer Club synth pad (Cmaj9 -> Am9 -> Fmaj9 -> G6/9 -> Em9 -> Cmaj9)
    pad_wav = AUDIO_DIR / "ambient_pad.wav"
    sr = 48000
    n = int(round(total_dur * sr))
    t = np.linspace(0.0, total_dur, n, endpoint=False, dtype=np.float64)
    chords = [
        [65.41, 130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [55.00, 110.00, 164.81, 196.00, 246.94, 329.63],  # Am9
        [87.31, 130.81, 164.81, 220.00, 261.63, 329.63],  # Fmaj9
        [98.00, 146.83, 196.00, 246.94, 293.66, 392.00],  # G6/9
        [82.41, 123.47, 196.00, 246.94, 293.66, 369.99],  # Em9
        [65.41, 130.81, 196.00, 246.94, 329.63, 392.00],  # Cmaj9 resolve
    ]
    seg = total_dur / len(chords)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    for idx, freqs in enumerate(chords):
        c0 = idx * seg
        c1 = (idx + 1) * seg
        fade = 1.5
        env = np.clip((t - (c0 - fade * 0.5)) / fade, 0.0, 1.0) * np.clip(((c1 + fade * 0.5) - t) / fade, 0.0, 1.0)
        env = env * env * (3.0 - 2.0 * env)
        for j, freq in enumerate(freqs):
            amp = 0.20 / (j + 1.1)
            det = 0.0021 * (1 if j % 2 == 0 else -1)
            lfo = 1.0 + 0.10 * np.sin(2.0 * math.pi * (0.18 + 0.04 * j) * t + j * 1.1)
            left += env * amp * lfo * np.sin(2.0 * math.pi * freq * (1.0 + det) * t + j * 0.6)
            right += env * amp * lfo * np.sin(2.0 * math.pi * freq * (1.0 - det) * t + j * 1.3)

    # Soft rhythmic shimmer pulse (subtle consumer club feel, very quiet underneath voice)
    shimmer = 0.035 * (0.5 + 0.5 * np.sin(2.0 * math.pi * 1.6 * t)) * np.sin(2.0 * math.pi * 523.25 * t)
    left += shimmer * 0.6
    right += shimmer * 0.4

    master_env = np.clip(t / 0.8, 0.0, 1.0) * np.clip((total_dur - t) / 1.4, 0.0, 1.0)
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    gain = 0.030 / peak
    stereo = np.stack(
        [np.clip(left * gain * master_env, -0.95, 0.95), np.clip(right * gain * master_env, -0.95, 0.95)],
        axis=1,
    )
    with wave.open(str(pad_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((stereo * 32767.0).astype(np.int16).tobytes())

    raw_mix = AUDIO_DIR / "raw_mix.wav"
    inputs = ["-i", str(pad_wav)]
    filters = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[bg]"]
    mix_labels = ["[bg]"]
    for i, sc in enumerate(scenes):
        inputs += ["-i", sc["mp3"]]
        delay_ms = int(round(sc["speech_start"] * 1000))
        lbl = f"[v{i + 1}]"
        filters.append(
            f"[{i + 1}:a]aresample=48000,highpass=f=75,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}{lbl}"
        )
        mix_labels.append(lbl)
    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,"
        f"apad=whole_dur={total_dur:.6f},atrim=0:{total_dur:.6f}[out]"
    )
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(raw_mix),
        ]
    )

    # 2-pass linear loudnorm to -14.0 LUFS, TP -1.5 dBFS
    p1 = subprocess.run(
        ["ffmpeg", "-i", str(raw_mix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"loudnorm pass 1 failed:\n{p1.stderr[-800:]}")
    stats = json.loads(m.group(0))

    master_wav = AUDIO_DIR / "master_audio.wav"
    ln_filter = (
        f"loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']},apad=whole_dur={total_dur:.6f},atrim=0:{total_dur:.6f}"
    )
    subprocess.check_call(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(raw_mix),
            "-af",
            ln_filter,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(master_wav),
        ]
    )

    timeline = {
        "fps": FPS,
        "total_frames": total_frames,
        "total_duration": total_dur,
        "master_wav": str(master_wav),
        "scenes": scenes,
    }
    (AUDIO_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    return timeline


def to_data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build_stage_html(pdata: dict[str, Any], timeline: dict[str, Any], captures: dict[str, Path]) -> Path:
    """Build 1920x1080 Base Consumer Collectible Club stage (Midnight Indigo + Cobalt + Coral + Violet Foil)."""
    scenes = timeline["scenes"]
    s1, s2, s3, s4, s5, s6 = scenes
    stats = pdata["feed"]["stats"]
    proof = pdata["proof"]

    total_b20 = int(stats["totalB20Stocks"])
    cl_feeds = int(stats["activeChainlinkNavFeeds"])
    active_mults = int(stats["corporateActionAdjustedStocks"])
    total_txs = int(proof["gasSummary"]["totalConfirmedTxs"])

    # 6 verified headline Base Sepolia proof rows straight from sepolia_proof.json
    proof_rows = [
        {
            "tag": "GATE · #65639959",
            "action": "ClubPolicyGate Permanently Flags US Address (0x...5555)",
            "detail": "tx: 0x12777d7fea5d12a169e6...125598c · eth_call reverts 0xda7925d6",
            "badge": "US BLOCKED ✓",
            "tone": "cr",
        },
        {
            "tag": "MINT #1 · #65640058",
            "action": "Mint $ANTc Pioneer On-Chain Base64 SVG Gift Card (10.00 raw)",
            "detail": "tx: 0xde056af4b0320a8c1913...f0a85f0 · zero external IPFS",
            "badge": "100% ON-CHAIN ✓",
            "tone": "cb",
        },
        {
            "tag": "2:1 SPLIT · #65640076",
            "action": "Live $ANTc 2:1 Split Auto-Updates tokenURI(1) -> 20.0000 Shares",
            "detail": "tx: 0x30a442bd6252abf3b1e9...31d4e4 · NAV sync: 0x1a94ccfe...f1d4ca",
            "badge": "2.0000x LIVE ✓",
            "tone": "vl",
        },
        {
            "tag": "SQRT VOTE · #65640088",
            "action": "Capped Sqrt Conviction Votes Cast on $ANTc & $SPCXc Clubs",
            "detail": "tx: 0x1436f20f05f943c52a5b...12e5b19 · power = 6,217 (anti-whale)",
            "badge": "FAIR POLL ✓",
            "tone": "mn",
        },
        {
            "tag": "PERK #1 · #65640108",
            "action": "Whale Perk #1 Claimed Post-Split ($3,865.60 Tier Preserved!)",
            "detail": "tx: 0x25fcea9809026887f7f0...631716e6 · 1-claim anti-sybil pass",
            "badge": "WHALE KEPT ✓",
            "tone": "mn",
        },
        {
            "tag": "REDEEM #3 · #65640114",
            "action": "Redeem $SNDKc Card #3 (20.0000 Shares) -> Soulbound Stub",
            "detail": "tx: 0xdbc421959c7d5d862323...6028533 · totalLocked = 0 wei",
            "badge": "0 WEI LEAK ✓",
            "tone": "am",
        },
    ]

    proof_rows_html = "\n".join(
        f"""
        <div class="tx-row" id="txRow{i}">
          <div class="tx-net">{html.escape(r['tag'])}</div>
          <div>
            <div class="tx-act">{html.escape(r['action'])}</div>
            <div class="tx-hash">{html.escape(r['detail'])}</div>
          </div>
          <div class="tx-badge {r['tone']}">{html.escape(r['badge'])}</div>
        </div>
        """
        for i, r in enumerate(proof_rows, 1)
    )

    def split_captions(sc: dict[str, Any], lines: list[str]) -> list[list[Any]]:
        t0, t1 = sc["scene_start"], sc["scene_end"]
        span = t1 - t0
        weights = [max(len(re.sub(r"<[^>]+>", "", ln)), 15) for ln in lines]
        wsum = sum(weights)
        out = []
        acc = t0
        for idx, (ln, w) in enumerate(zip(lines, weights)):
            nxt = t1 if idx == len(lines) - 1 else round(acc + span * (w / wsum), 3)
            out.append([round(acc, 3), nxt, ln])
            acc = nxt
        return out

    captions = (
        split_captions(
            s1,
            [
                '<span class="cb">StockClub</span> turns Base B20 stocks into <span class="cr">100% on-chain dynamic SVG Gift Cards</span> &amp; Holder Clubs — <span class="mn">zero token launch</span>.',
                f'Live Base Mainnet telemetry: <span class="cb">{total_b20} B20 stocks</span>, <span class="vl">{cl_feeds} Chainlink NAVs</span> &amp; <span class="cr">{active_mults} active multipliers</span> (<span class="cr">SNDKc 8.00x</span>, <span class="vl">SANc 1.0106x</span>).',
            ],
        )
        + split_captions(
            s2,
            [
                'Pick any B20 stock, select a <span class="vl">holographic foil edition</span>, add a dedication note &amp; preview <span class="cb">live split scaling</span> — <span class="mn">zero IPFS</span>.',
                'Redeeming unlocks exact B20 shares (<span class="mn">0 wei leak</span>) and flips the NFT into a <span class="am">Soulbound Commemorative Stub</span>.',
            ],
        )
        + split_captions(
            s3,
            [
                '4 Live Holder Clubs (<span class="cb">$ANTc</span>, <span class="vl">$NVDAc</span>, <span class="cb">$SPCXc</span>, <span class="cr">$SNDKc 8x</span>) + <span class="mn">Capped Sqrt Votes</span>: 30 × $100 holders outvote a $1M whale!',
                'Live Base Mainnet feed tracks <span class="cb">435 B20 stocks</span> &amp; live corporate-action multipliers (<span class="cr">SNDKc 8.00x</span>, <span class="vl">SANc 1.0106x</span>).',
                '<span class="mn">Split-Fairness Proof</span>: 8:1 split keeps exact <span class="mn">$3,865.60</span> &amp; <span class="vl">Whale</span> tier invariant — naive apps demote members <span class="cr">-88%</span>!',
            ],
        )
        + split_captions(
            s4,
            [
                '<span class="mn">LIVE RPC VERIFIED</span> from <span class="cb">sepolia.base.org</span>: 3 real on-chain Base64 SVG <span class="vl">tokenURI()</span> cards rendered live in browser.',
                'Card #1 auto-updated to <span class="cb">20.0000 shares @ 2.0000x</span>, Card #3 is a <span class="am">Soulbound Stub</span>, and US reverts <span class="cr">0xda7925d6</span>.',
            ],
        )
        + split_captions(
            s5,
            [
                '<span class="mn">34 / 34 Foundry tests PASS</span> (<span class="vl">0 warnings</span>, <span class="cb">1,600 stateful invariant calls</span>) + <span class="mn">12 / 12 Node BigInt parity</span> &amp; <span class="cr">34 Sepolia TXs</span>.',
            ],
        )
        + split_captions(
            s6,
            [
                '<span class="cb">Base Builder Quest · Track 1: Meme &amp; Community Economies</span> — Try <span class="cr">StockClub</span> live &amp; verify on BaseScan.',
            ],
        )
    )

    stage_cfg = {
        "total": timeline["total_duration"],
        "boundaries": [
            s1["scene_start"],
            s2["scene_start"],
            s3["scene_start"],
            s4["scene_start"],
            s5["scene_start"],
            s6["scene_start"],
        ],
        "captions": captions,
        "proofCount": len(proof_rows),
    }

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, initial-scale=1.0" />
<title>StockClub — 90s Broadcast Demo</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet" />
<style>
  :root {{
    --bg: #070a14;
    --bg2: #0b0f22;
    --card: rgba(15, 20, 44, 0.92);
    --card2: rgba(20, 26, 56, 0.95);
    --cobalt: #2563eb;
    --cyan: #38bdf8;
    --cyan-dim: rgba(56, 189, 248, 0.16);
    --coral: #ff5e7d;
    --coral-dim: rgba(255, 94, 125, 0.18);
    --violet: #8b5cf6;
    --violet-bright: #c4b5fd;
    --violet-dim: rgba(139, 92, 246, 0.20);
    --mint: #34d399;
    --mint-dim: rgba(52, 211, 153, 0.16);
    --amber: #fbbf24;
    --amber-dim: rgba(251, 191, 36, 0.18);
    --border-foil: rgba(139, 92, 246, 0.36);
    --text: #f8faff;
    --muted: #94a3c8;
    --display: 'Space Grotesk', 'Segoe UI', system-ui, sans-serif;
    --sans: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
    --mono: 'JetBrains Mono', 'Cascadia Code', Consolas, monospace;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px; height: 1080px; overflow: hidden;
    background: var(--bg); color: var(--text); font-family: var(--sans);
    -webkit-font-smoothing: antialiased;
  }}
  #bg-canvas {{
    position: absolute; inset: 0;
    background:
      radial-gradient(1020px 620px at 8% 8%, rgba(37, 99, 235, 0.28), transparent 60%),
      radial-gradient(960px 600px at 92% 14%, rgba(255, 94, 125, 0.22), transparent 58%),
      radial-gradient(980px 580px at 52% 100%, rgba(139, 92, 246, 0.24), transparent 64%),
      linear-gradient(165deg, #090d1f 0%, #070a14 55%, #0a0c1d 100%);
  }}
  #bg-grid {{
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(139, 92, 246, 0.045) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.04) 1px, transparent 1px);
    background-size: 54px 54px;
  }}

  /* Top Broadcast Bar */
  .top-bar {{
    position: absolute; top: 0; left: 0; right: 0; height: 62px; padding: 0 36px;
    display: flex; align-items: center; justify-content: space-between;
    background: rgba(7, 10, 22, 0.92);
    border-bottom: 1px solid rgba(139, 92, 246, 0.34); z-index: 40;
  }}
  .brand-lockup {{ display: flex; align-items: center; gap: 11px; }}
  .brand-mark {{
    width: 38px; height: 38px; border-radius: 12px;
    background: linear-gradient(135deg, #2563eb, #8b5cf6 54%, #ff5e7d);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--display); font-size: 16px; font-weight: 700; color: #fff;
    box-shadow: 0 0 24px rgba(139, 92, 246, 0.55);
  }}
  .brand-name {{ font-family: var(--display); font-size: 21px; font-weight: 700; letter-spacing: -0.025em; color: #fff; }}
  .brand-tag {{
    font-family: var(--mono); font-size: 10.8px; font-weight: 700; color: #fda4af;
    background: var(--coral-dim); border: 1px solid rgba(255, 94, 125, 0.5);
    padding: 3px 10px; border-radius: 999px; white-space: nowrap;
  }}
  .chapter-pills {{ display: flex; align-items: center; gap: 6px; }}
  .ch-pill {{
    font-size: 11.6px; font-weight: 700; padding: 6px 11px; border-radius: 999px;
    color: var(--muted); background: rgba(16, 22, 48, 0.86); border: 1px solid rgba(255,255,255,0.09);
    white-space: nowrap;
  }}
  .ch-pill.active {{
    color: #fff;
    background: linear-gradient(90deg, #2563eb, #8b5cf6 52%, #ff5e7d);
    border-color: rgba(255,255,255,0.45);
    box-shadow: 0 0 20px rgba(139, 92, 246, 0.55);
  }}
  .ch-pill.done {{
    color: var(--cyan); border-color: rgba(56, 189, 248, 0.45); background: var(--cyan-dim);
  }}
  .live-badge {{
    display: flex; align-items: center; gap: 8px; font-family: var(--mono); font-size: 11px; font-weight: 700;
    color: var(--mint); background: var(--mint-dim); border: 1px solid rgba(52, 211, 153, 0.48);
    padding: 5px 12px; border-radius: 999px; white-space: nowrap;
  }}
  .pulse-dot {{ width: 8px; height: 8px; border-radius: 50%; background: var(--mint); box-shadow: 0 0 12px var(--mint); }}
  .progress-track {{ position: absolute; left: 0; right: 0; bottom: -1px; height: 3px; background: rgba(255,255,255,0.06); }}
  .progress-fill {{ height: 100%; width: 0%; background: linear-gradient(90deg, #38bdf8, #8b5cf6 50%, #ff5e7d); }}

  /* Stage */
  .stage {{ position: absolute; top: 62px; left: 0; right: 0; bottom: 82px; padding: 20px 38px 14px 38px; overflow: hidden; }}
  .scene {{ position: absolute; inset: 20px 38px 14px 38px; opacity: 0; pointer-events: none; }}

  /* Holographic Browser Mockup (16:9 viewport matching real 1920x1080 DPR 2 captures) */
  .browser-frame {{
    background: #070818; border-radius: 18px;
    border: 1.5px solid rgba(139, 92, 246, 0.52);
    box-shadow: 0 24px 70px rgba(2, 4, 18, 0.82), 0 0 42px rgba(37, 99, 235, 0.22);
    overflow: hidden; display: flex; flex-direction: column; position: relative;
    align-self: center; width: 100%; aspect-ratio: 1920 / 1190; max-height: 100%;
  }}
  .browser-bar {{
    height: 36px; background: #10142d; border-bottom: 1px solid rgba(139, 92, 246, 0.24);
    padding: 0 14px; display: flex; align-items: center; gap: 10px; flex-shrink: 0;
  }}
  .mac-dots {{ display: flex; gap: 6px; }}
  .mac-dots span {{ width: 10px; height: 10px; border-radius: 50%; }}
  .mac-dots .d1 {{ background: #ff5e7d; }} .mac-dots .d2 {{ background: #fbbf24; }} .mac-dots .d3 {{ background: #34d399; }}
  .url-pill {{
    flex: 1; background: rgba(7, 10, 22, 0.92); border: 1px solid rgba(139, 92, 246, 0.28); border-radius: 8px;
    padding: 3px 12px; font-family: var(--mono); font-size: 11.6px; color: #cbd5e1;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .url-tag {{
    font-family: var(--mono); font-size: 10.8px; font-weight: 700; padding: 3px 10px; border-radius: 6px;
    background: var(--violet-dim); color: var(--violet-bright); border: 1px solid rgba(167, 139, 250, 0.5); white-space: nowrap;
  }}
  .url-tag.cb {{ background: var(--cyan-dim); color: var(--cyan); border-color: rgba(56, 189, 248, 0.52); }}
  .url-tag.cr {{ background: var(--coral-dim); color: #fda4af; border-color: rgba(255, 94, 125, 0.52); }}
  .url-tag.mn {{ background: var(--mint-dim); color: var(--mint); border-color: rgba(52, 211, 153, 0.52); }}
  .url-tag.am {{ background: var(--amber-dim); color: var(--amber); border-color: rgba(251, 191, 36, 0.55); }}
  .browser-viewport {{ position: relative; flex: 1; overflow: hidden; background: #070818; }}
  .browser-viewport img {{
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: top center;
    transform-origin: center top;
  }}
  .browser-footer {{
    height: 36px; flex-shrink: 0; padding: 0 16px;
    display: flex; align-items: center; justify-content: space-between;
    background: #0e1330; border-top: 1px solid rgba(139, 92, 246, 0.4);
    font-family: var(--mono); font-size: 11.8px; font-weight: 700; color: var(--cyan);
  }}
  .browser-footer.mn {{ border-top-color: rgba(52, 211, 153, 0.5); color: var(--mint); background: rgba(7, 29, 27, 0.96); }}
  .browser-footer.cr {{ border-top-color: rgba(255, 94, 125, 0.52); color: #fda4af; background: rgba(34, 11, 24, 0.96); }}
  .browser-footer.am {{ border-top-color: rgba(251, 191, 36, 0.52); color: var(--amber); background: rgba(32, 24, 9, 0.96); }}
  .browser-footer.vl {{ border-top-color: rgba(167, 139, 250, 0.52); color: var(--violet-bright); background: rgba(23, 15, 48, 0.96); }}

  /* Scene 1: Hero & Hook */
  .s1-grid {{ display: grid; grid-template-columns: 585px 1fr; gap: 26px; height: 100%; align-items: stretch; }}
  .s1-left {{ display: flex; flex-direction: column; justify-content: center; gap: 15px; }}
  .eyebrow {{
    display: inline-flex; align-items: center; gap: 8px; align-self: flex-start;
    font-family: var(--mono); font-size: 11.2px; font-weight: 700; letter-spacing: 0.04em;
    color: var(--cyan); background: var(--cyan-dim); border: 1px solid rgba(56, 189, 248, 0.45);
    padding: 5px 13px; border-radius: 999px;
  }}
  .hero-title {{ font-family: var(--display); font-size: 52px; font-weight: 700; line-height: 1.03; letter-spacing: -0.03em; color: #fff; }}
  .hero-title .grad {{
    background: linear-gradient(95deg, #38bdf8, #a78bfa 48%, #ff5e7d);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }}
  .hero-sub {{ font-size: 16.8px; line-height: 1.48; color: #cbd5e1; }}
  .hero-sub code {{
    font-family: var(--mono); font-size: 14.2px; color: #fda4af;
    background: rgba(255, 94, 125, 0.16); padding: 2px 7px; border-radius: 5px;
  }}
  .compare-box {{
    display: grid; grid-template-columns: 1fr 24px 1fr; align-items: center; gap: 10px;
    background: var(--card); border: 1px solid var(--border-foil); border-radius: 15px; padding: 14px 15px;
  }}
  .cmp h4 {{ font-family: var(--mono); font-size: 10.6px; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 5px; }}
  .cmp.bad h4 {{ color: var(--coral); }} .cmp.good h4 {{ color: var(--mint); }}
  .cmp p {{ font-size: 13px; color: #e2e8f0; line-height: 1.38; font-weight: 500; }}
  .cmp-arrow {{ text-align: center; font-size: 20px; font-weight: 700; color: var(--violet-bright); }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 11px; }}
  .kpi-card {{ background: var(--card); border: 1px solid rgba(139, 92, 246, 0.28); border-radius: 14px; padding: 12px 14px; }}
  .kpi-lbl {{ font-family: var(--mono); font-size: 10.2px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi-val {{ font-family: var(--mono); font-size: 23px; font-weight: 700; margin-top: 4px; color: var(--cyan); }}
  .kpi-val.cr {{ color: var(--coral); }}
  .kpi-val.mn {{ color: var(--mint); }}
  .kpi-note {{ font-size: 11.4px; color: #94a3c8; margin-top: 2px; }}
  .ticker-strip {{
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.24), rgba(139, 92, 246, 0.24), rgba(255, 94, 125, 0.22));
    border: 1px solid rgba(167, 139, 250, 0.55); border-radius: 13px; padding: 11px 15px; font-family: var(--mono);
  }}
  .ticker-lbl {{ font-size: 11.2px; color: #f1f5f9; font-weight: 700; white-space: nowrap; }}
  .ticker-num {{ font-size: 14px; font-weight: 700; color: var(--mint); white-space: nowrap; }}

  /* Shared Two-Column Showcase Layout (Scenes 2, 3, 4) */
  .split-grid {{ display: grid; grid-template-columns: 545px 1fr; gap: 26px; height: 100%; align-items: stretch; }}
  .split-left {{ display: flex; flex-direction: column; justify-content: space-between; gap: 11px; }}
  .sec-head {{ font-family: var(--display); font-size: 32px; font-weight: 700; letter-spacing: -0.025em; line-height: 1.12; color: #fff; }}
  .sec-head .cb {{ color: var(--cyan); }}
  .sec-head .cr {{ color: var(--coral); }}
  .sec-head .vl {{ color: var(--violet-bright); }}
  .sec-head .mn {{ color: var(--mint); }}
  .step-card {{
    background: var(--card); border: 1.5px solid rgba(148, 163, 200, 0.14); border-radius: 14px; padding: 13px 15px;
  }}
  .step-card.lit-cb {{ border-color: var(--cyan); background: rgba(11, 25, 56, 0.95); box-shadow: 0 0 24px rgba(56, 189, 248, 0.24); }}
  .step-card.lit-vl {{ border-color: var(--violet-bright); background: rgba(24, 16, 56, 0.95); box-shadow: 0 0 24px rgba(139, 92, 246, 0.26); }}
  .step-card.lit-cr {{ border-color: var(--coral); background: rgba(38, 13, 30, 0.95); box-shadow: 0 0 24px rgba(255, 94, 125, 0.25); }}
  .step-card.lit-mn {{ border-color: var(--mint); background: rgba(9, 31, 30, 0.95); box-shadow: 0 0 24px rgba(52, 211, 153, 0.24); }}
  .step-card.lit-am {{ border-color: var(--amber); background: rgba(34, 24, 11, 0.95); box-shadow: 0 0 24px rgba(251, 191, 36, 0.24); }}
  .step-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; gap: 8px; }}
  .step-name {{ font-family: var(--display); font-size: 15.6px; font-weight: 700; color: #fff; }}
  .step-pill {{ font-family: var(--mono); font-size: 10.4px; font-weight: 700; padding: 3px 9px; border-radius: 999px; background: var(--cyan-dim); color: var(--cyan); white-space: nowrap; }}
  .step-pill.cr {{ background: var(--coral-dim); color: #fda4af; }}
  .step-pill.vl {{ background: var(--violet-dim); color: var(--violet-bright); }}
  .step-pill.mn {{ background: var(--mint-dim); color: var(--mint); }}
  .step-pill.am {{ background: var(--amber-dim); color: var(--amber); }}
  .step-body {{ font-size: 13px; line-height: 1.44; color: #cbd5e1; }}
  .step-body code {{ font-family: var(--mono); font-size: 11.6px; color: #bae6fd; background: rgba(56, 189, 248, 0.14); padding: 1px 6px; border-radius: 4px; }}
  .code-box {{
    background: #080c1c; border: 1px solid rgba(56, 189, 248, 0.36); border-radius: 12px; padding: 11px 14px;
    font-family: var(--mono); font-size: 11.8px; line-height: 1.54; color: #cbd5e1;
  }}
  .code-box .kw {{ color: var(--coral); }} .code-box .fn {{ color: var(--cyan); }} .code-box .cm {{ color: #64748b; }}

  /* Scene 5: Base Sepolia 34-TX Ledger + 34/34 Foundry & 12/12 Node Proof Slide */
  .s5-grid {{ display: grid; grid-template-columns: 940px 1fr; gap: 26px; height: 100%; align-items: stretch; }}
  .s5-left {{ display: flex; flex-direction: column; gap: 12px; }}
  .tx-table {{
    background: var(--card); border: 1.5px solid var(--border-foil); border-radius: 16px; overflow: hidden; flex: 1; display: flex; flex-direction: column;
  }}
  .tx-head {{
    display: grid; grid-template-columns: 185px 1fr 145px; padding: 11px 18px;
    background: linear-gradient(90deg, rgba(37, 99, 235, 0.24), rgba(139, 92, 246, 0.20));
    border-bottom: 1px solid var(--border-foil);
    font-family: var(--mono); font-size: 11.5px; font-weight: 700; color: var(--cyan); text-transform: uppercase;
  }}
  .tx-row {{
    display: grid; grid-template-columns: 185px 1fr 145px; padding: 10px 18px; align-items: center;
    border-bottom: 1px solid rgba(255,255,255,0.06); flex: 1;
  }}
  .tx-row:last-child {{ border-bottom: none; }}
  .tx-row.active {{ background: linear-gradient(90deg, rgba(37, 99, 235, 0.22), rgba(139, 92, 246, 0.16), rgba(255, 94, 125, 0.12)); box-shadow: inset 4px 0 0 #38bdf8; }}
  .tx-net {{ font-family: var(--mono); font-size: 11.4px; font-weight: 700; color: var(--violet-bright); }}
  .tx-act {{ font-size: 13.8px; font-weight: 700; color: #fff; }}
  .tx-hash {{ font-family: var(--mono); font-size: 10.8px; color: #94a3c8; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .tx-badge {{
    justify-self: end; font-family: var(--mono); font-size: 10.4px; font-weight: 700; padding: 4px 10px; border-radius: 999px; white-space: nowrap;
  }}
  .tx-badge.mn {{ background: var(--mint-dim); color: var(--mint); border: 1px solid rgba(52, 211, 153, 0.48); }}
  .tx-badge.cb {{ background: var(--cyan-dim); color: var(--cyan); border: 1px solid rgba(56, 189, 248, 0.48); }}
  .tx-badge.vl {{ background: var(--violet-dim); color: var(--violet-bright); border: 1px solid rgba(167, 139, 250, 0.48); }}
  .tx-badge.cr {{ background: var(--coral-dim); color: #fda4af; border: 1px solid rgba(255, 94, 125, 0.48); }}
  .tx-badge.am {{ background: var(--amber-dim); color: var(--amber); border: 1px solid rgba(251, 191, 36, 0.5); }}

  .term-box {{
    background: #080b19; border: 1.5px solid rgba(56, 189, 248, 0.44); border-radius: 16px;
    display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 22px 55px rgba(0,0,0,0.68);
  }}
  .term-head {{
    height: 38px; padding: 0 16px; background: #101530; border-bottom: 1px solid rgba(139, 92, 246, 0.25);
    display: flex; align-items: center; justify-content: space-between; font-family: var(--mono); font-size: 11.4px; color: var(--muted);
  }}
  .term-body {{ flex: 1; padding: 14px 18px; font-family: var(--mono); font-size: 12.2px; line-height: 1.44; overflow: hidden; display: flex; flex-direction: column; gap: 8px; }}
  #termScroll {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; }}
  .term-cmd {{ color: var(--cyan); font-weight: 700; flex-shrink: 0; }}
  .t-line {{ color: #d5e2f5; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .t-pass {{ color: var(--mint); font-weight: 700; }}
  .t-ok {{ color: #fda4af; font-weight: 700; display: inline-block; margin-top: 4px; }}
  .term-foot {{
    padding: 13px 18px; background: linear-gradient(90deg, rgba(37, 99, 235, 0.20), rgba(139, 92, 246, 0.18));
    border-top: 1px solid rgba(56, 189, 248, 0.36);
    display: flex; align-items: center; justify-content: space-between;
  }}
  .pass-big {{ font-family: var(--mono); font-size: 17.5px; font-weight: 700; color: var(--mint); }}
  .pass-sub {{ font-size: 11.5px; color: #bae6fd; margin-top: 2px; }}

  /* Scene 6: Closing CTA & Compliance */
  .s6-wrap {{
    height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px; text-align: center;
  }}
  .s6-wrap .eyebrow {{ align-self: center; }}
  .cta-logo-row {{ display: flex; align-items: center; gap: 18px; }}
  .cta-icon {{
    width: 72px; height: 72px; border-radius: 20px;
    background: linear-gradient(135deg, #2563eb, #8b5cf6 52%, #ff5e7d);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--display); font-size: 30px; font-weight: 700; color: #fff;
    box-shadow: 0 0 46px rgba(139, 92, 246, 0.55), 0 0 26px rgba(255, 94, 125, 0.35);
  }}
  .cta-title {{ font-family: var(--display); font-size: 64px; font-weight: 700; letter-spacing: -0.035em; color: #fff; }}
  .cta-sub {{ font-size: 21px; color: #cbd5e1; max-width: 1320px; line-height: 1.42; }}
  .cta-chips {{ display: flex; flex-wrap: wrap; gap: 12px; justify-content: center; }}
  .cta-chip {{
    font-family: var(--mono); font-size: 13px; font-weight: 700; padding: 8px 16px; border-radius: 999px;
    background: var(--cyan-dim); color: var(--cyan); border: 1px solid rgba(56, 189, 248, 0.48);
  }}
  .cta-chip.vl {{ background: var(--violet-dim); color: var(--violet-bright); border-color: rgba(167, 139, 250, 0.5); }}
  .cta-chip.mn {{ background: var(--mint-dim); color: var(--mint); border-color: rgba(52, 211, 153, 0.48); }}
  .cta-chip.cr {{ background: var(--coral-dim); color: #fda4af; border-color: rgba(255, 94, 125, 0.5); }}
  .cta-links {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; width: 100%; max-width: 1660px; margin-top: 6px; }}
  .link-card {{
    background: var(--card2); border: 1.5px solid rgba(139, 92, 246, 0.48); border-radius: 16px; padding: 20px 22px; text-align: left;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.42);
  }}
  .link-lbl {{ font-family: var(--mono); font-size: 11.4px; color: var(--coral); font-weight: 700; text-transform: uppercase; margin-bottom: 8px; }}
  .link-url {{ font-family: var(--mono); font-size: 14.4px; color: #fff; font-weight: 600; word-break: break-all; }}
  .cta-compliance {{
    font-family: var(--mono); font-size: 12.6px; color: #fde68a;
    background: rgba(251, 191, 36, 0.12); border: 1px solid rgba(251, 191, 36, 0.44);
    padding: 8px 18px; border-radius: 10px;
  }}

  /* Bottom 1-Line Subtitle Ribbon */
  .sub-bar {{
    position: absolute; left: 0; right: 0; bottom: 0; height: 82px; padding: 0 38px;
    display: flex; align-items: center; justify-content: center;
    background: linear-gradient(180deg, rgba(7,10,20,0.0), rgba(7,10,20,0.97) 36%); z-index: 45;
  }}
  .sub-pill {{
    background: rgba(13, 18, 40, 0.96); border: 1px solid rgba(139, 92, 246, 0.45); border-radius: 13px;
    padding: 11px 24px; font-size: 18.8px; font-weight: 600; color: #f8faff;
    white-space: nowrap; max-width: 1840px; overflow: hidden; text-overflow: ellipsis;
    box-shadow: 0 10px 30px rgba(0,0,0,0.65);
  }}
  .sub-pill .cb {{ color: var(--cyan); font-weight: 700; }}
  .sub-pill .cr {{ color: var(--coral); font-weight: 700; }}
  .sub-pill .vl {{ color: var(--violet-bright); font-weight: 700; }}
  .sub-pill .mn {{ color: var(--mint); font-weight: 700; }}
  .sub-pill .am {{ color: var(--amber); font-weight: 700; }}
</style>
</head>
<body>
  <div id="bg-canvas"></div>
  <div id="bg-grid"></div>

  <!-- Top Broadcast Bar -->
  <div class="top-bar">
    <div class="brand-lockup">
      <div class="brand-mark">SC</div>
      <div class="brand-name">StockClub</div>
      <div class="brand-tag">Track 1 · Meme &amp; Community ($61K)</div>
    </div>
    <div class="chapter-pills">
      <div class="ch-pill active" id="ch1">01 · B20 Gifts</div>
      <div class="ch-pill" id="ch2">02 · Card Studio</div>
      <div class="ch-pill" id="ch3">03 · Holder Clubs</div>
      <div class="ch-pill" id="ch4">04 · Live Sepolia</div>
      <div class="ch-pill" id="ch5">05 · Audits &amp; TXs</div>
      <div class="ch-pill" id="ch6">06 · Launch Links</div>
    </div>
    <div class="live-badge"><span class="pulse-dot" id="liveDot"></span>BASE 8453 FEED · SEPOLIA 84532</div>
    <div class="progress-track"><div class="progress-fill" id="progFill"></div></div>
  </div>

  <div class="stage">
    <!-- SCENE 1: HOOK & LIVE BASE MAINNET HERO (Bright & Sharp at Frame 0!) -->
    <div class="scene" id="scene1" style="opacity:1;">
      <div class="s1-grid">
        <div class="s1-left">
          <div class="eyebrow">● BASE BUILDER QUEST · TRACK 1: MEME &amp; COMMUNITY ECONOMIES</div>
          <div class="hero-title">StockClub<br/><span class="grad">On-Chain B20 Gifts</span></div>
          <div class="hero-sub">
            Turn Coinbase's Base B20 stocks (<code>$ANTc</code>, <code>$SPCXc</code>, <code>$NVDAc</code>, <code>$SNDKc 8x</code>) into
            100% on-chain dynamic SVG Gift Cards &amp; split-fair Holder Clubs — with zero token launch.
          </div>
          <div class="compare-box">
            <div class="cmp bad">
              <h4>Naive Stock Apps</h4>
              <p>Static art &amp; raw balances break on <code>2:1</code> / <code>8:1</code> splits — wrongly kicking honest holders out.</p>
            </div>
            <div class="cmp-arrow">→</div>
            <div class="cmp good">
              <h4>StockClub On-Chain</h4>
              <p>Dynamic SVG reads <code>raw × mult / 1e18</code> live — <strong>0 wei</strong> leak &amp; split-proof tiers.</p>
            </div>
          </div>
          <div class="kpi-row">
            <div class="kpi-card">
              <div class="kpi-lbl">Base Mainnet B20</div>
              <div class="kpi-val">{total_b20} / {cl_feeds}</div>
              <div class="kpi-note">Stocks &amp; Chainlink NAV</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-lbl">Live Multipliers</div>
              <div class="kpi-val cr">{active_mults} Active</div>
              <div class="kpi-note">SNDKc 8x · SANc 1.01x</div>
            </div>
            <div class="kpi-card">
              <div class="kpi-lbl">Sepolia Proof</div>
              <div class="kpi-val mn">{total_txs} TXs</div>
              <div class="kpi-note">7 Contracts · Zero Token</div>
            </div>
          </div>
          <div class="ticker-strip">
            <span class="ticker-lbl">LIVE SEPOLIA CARD #1 · 2:1 SPLIT AUTO-UPDATE</span>
            <span class="ticker-num">20.0000 $ANTc @ 2.0000x ✓</span>
          </div>
        </div>

        <div class="browser-frame">
          <div class="browser-bar">
            <div class="mac-dots"><span class="d1"></span><span class="d2"></span><span class="d3"></span></div>
            <div class="url-pill">{html.escape(LIVE_WEB_URL)}</div>
            <div class="url-tag mn">435 B20 · 14 NAV · 34 TXS</div>
          </div>
          <div class="browser-viewport">
            <img id="imgHero" src="{to_data_uri(captures['web_hero'])}" alt="StockClub Live Hero & On-Chain Card #1" />
          </div>
          <div class="browser-footer mn">
            <span>✓ Live Base Sepolia tokenURI(1) Holographic Card ($ANTc · 20.0000 shares @ 2.0000x)</span>
            <span>ZERO TOKEN LAUNCH</span>
          </div>
        </div>
      </div>
    </div>

    <!-- SCENE 2: INTERACTIVE GIFTABLE STOCK COLLECTIBLE CARD STUDIO -->
    <div class="scene" id="scene2">
      <div class="split-grid">
        <div class="split-left">
          <div>
            <div class="eyebrow" style="margin-bottom:8px;">IDEA 1 · GIFTABLE B20 STOCK COLLECTIBLE CARD STUDIO</div>
            <div class="sec-head">100% On-Chain <span class="cb">Dynamic SVG</span> <span class="cr">Cards</span></div>
          </div>

          <div class="step-card lit-cb" id="s2Card1">
            <div class="step-top"><div class="step-name">1. Pick Any of 435 B20 Stocks + Foil</div><span class="step-pill">4 FOIL EDITIONS</span></div>
            <div class="step-body">Choose <code>Pioneer</code>, <code>Split Survivor</code>, <code>Orbit Club</code>, or <code>Diamond Bull</code> foil, write an ASCII dedication note, export <code>.svg</code> or share via URL hash.</div>
          </div>

          <div class="step-card" id="s2Card2">
            <div class="step-top"><div class="step-name">2. Live Corporate-Action Scaling</div><span class="step-pill vl">ZERO IPFS</span></div>
            <div class="step-body">Rendered purely inside Solidity <code>ClubSvgLib</code>: when a <code>2:1</code> or <code>8:1</code> split hits, claimable shares &amp; multiplier badges update on-chain automatically.</div>
          </div>

          <div class="step-card" id="s2Card3">
            <div class="step-top"><div class="step-name">3. Zero-Leak Redeem → Soulbound Stub</div><span class="step-pill am">0 WEI LEAK</span></div>
            <div class="step-body">Unwrapping returns exact locked B20 equity with <code>0 wei</code> residual while converting the collectible into a permanent <code>REDEEMED - SOULBOUND STUB</code>!</div>
          </div>

          <div class="code-box">
            <span class="cm">// StockGiftCardNFT.sol — live on-chain SVG share balance</span><br/>
            <span class="kw">uint256</span> eff = (g.rawAmount * equity.<span class="fn">multiplier</span>()) / <span class="fn">1e18</span>;<br/>
            <span class="cm">// Unwrap: 0 wei residual + non-transferable Soulbound Stub</span>
          </div>
        </div>

        <div class="browser-frame">
          <div class="browser-bar">
            <div class="mac-dots"><span class="d1"></span><span class="d2"></span><span class="d3"></span></div>
            <div class="url-pill" id="s2Url">{html.escape(LIVE_WEB_URL)}#studio — $SPCXc Orbit Club Foil (2:1 Split)</div>
            <div class="url-tag cb" id="s2Tag">ORBIT CLUB · 2:1 SPLIT LIVE</div>
          </div>
          <div class="browser-viewport">
            <img id="imgStudioLive" src="{to_data_uri(captures['web_studio_live'])}" alt="StockClub Giftable Card Studio Live Active Foil" />
            <img id="imgStudioStub" src="{to_data_uri(captures['web_studio_stub'])}" alt="StockClub Giftable Card Studio Redeemed Soulbound Stub" style="opacity:0;" />
          </div>
          <div class="browser-footer" id="s2Callout">
            <span id="s2CalloutText">$SPCXc Orbit Club Foil: 10 raw × 2:1 Split = 20.0000 shares live on-chain</span>
            <span id="s2CalloutBadge">ACTIVE GIFT</span>
          </div>
        </div>
      </div>
    </div>

    <!-- SCENE 3: HOLDER CONVICTION CLUBS, ANTI-WHALE SQRT POLLS & SPLIT-FAIRNESS SIMULATOR -->
    <div class="scene" id="scene3">
      <div class="split-grid">
        <div class="split-left">
          <div>
            <div class="eyebrow" style="margin-bottom:8px;">IDEAS 2 &amp; 3 · HOLDER CLUBS · SQRT POLLS · SPLIT FAIRNESS</div>
            <div class="sec-head">Conviction <span class="vl">Clubs</span> &amp; <span class="mn">Fair Tiers</span></div>
          </div>

          <div class="step-card lit-vl" id="s3Card1">
            <div class="step-top"><div class="step-name">1. 4 Live Clubs &amp; Anti-Whale Sqrt Polls</div><span class="step-pill vl">30,000 &gt; 25,000</span></div>
            <div class="step-body"><code>$ANTc AI Pioneers</code>, <code>$NVDAc Compute Cartel</code>, <code>$SPCXc Orbit Club</code> &amp; <code>$SNDKc 8x Split Survivors</code>: 30 regular <code>$100</code> holders outvote a <code>$1,000,000</code> whale!</div>
          </div>

          <div class="step-card" id="s3Card2">
            <div class="step-top"><div class="step-name">2. Live Base Mainnet B20 Roster</div><span class="step-pill">435 B20 · 14 NAV</span></div>
            <div class="step-body">Streams read-only Coinbase B20 catalog &amp; live Chainlink NAVs across <code>SNDKc 8.00x</code>, <code>SANc 1.0106x</code>, <code>NVDAc 1.0005x</code>, <code>ANTc</code>, <code>SPCXc</code> &amp; <code>TSLAc</code>.</div>
          </div>

          <div class="step-card" id="s3Card3">
            <div class="step-top"><div class="step-name">3. Split-Fairness Tier Proof (8:1 Split)</div><span class="step-pill mn">$3,865.60 INVARIANT</span></div>
            <div class="step-body">40 raw <code>$ANTc</code> through an <code>8:1</code> split keeps exact <code>$3,865.60</code> &amp; <code>Whale</code> tier invariant (<code>6,217</code> power), while naive apps cut value <code>-88%</code> &amp; demote to <code>Holder</code>!</div>
          </div>

          <div class="code-box">
            <span class="cm">// ConvictionClubHub.sol — capped sqrt voting power</span><br/>
            <span class="kw">uint256</span> pwr = <span class="fn">min</span>(<span class="fn">25_000</span>, <span class="fn">sqrt</span>(economicUsd8 / <span class="fn">1e4</span>));<br/>
            <span class="cm">// Gift cards + wallet B20 both count continuously!</span>
          </div>
        </div>

        <div class="browser-frame">
          <div class="browser-bar">
            <div class="mac-dots"><span class="d1"></span><span class="d2"></span><span class="d3"></span></div>
            <div class="url-pill" id="s3Url">{html.escape(LIVE_WEB_URL)}#clubs — Holder Clubs &amp; Capped Sqrt Polls</div>
            <div class="url-tag" id="s3Tag">4 LIVE CLUBS · SQRT POLL</div>
          </div>
          <div class="browser-viewport">
            <img id="imgClubs" src="{to_data_uri(captures['web_clubs'])}" alt="Holder Conviction Clubs & Anti-Whale Sqrt Voting" />
            <img id="imgFeed" src="{to_data_uri(captures['web_feed'])}" alt="Live Base Mainnet B20 Community Feed" style="opacity:0;" />
            <img id="imgSplitSim" src="{to_data_uri(captures['web_split_sim'])}" alt="Split-Fairness Tier Simulator $3,865.60 Whale Invariant" style="opacity:0;" />
          </div>
          <div class="browser-footer vl" id="s3Callout">
            <span id="s3CalloutText">Community Sovereignty Wins: 30 × $100 Holders (30,000) Outvote $1,000,000 Whale (25,000)</span>
            <span id="s3CalloutBadge">ANTI-WHALE PROOF</span>
          </div>
        </div>
      </div>
    </div>

    <!-- SCENE 4: LIVE BASE SEPOLIA (84532) PROOF EXPLORER (LIVE RPC VERIFIED!) -->
    <div class="scene" id="scene4">
      <div class="split-grid">
        <div class="split-left">
          <div>
            <div class="eyebrow" style="margin-bottom:8px;">LIVE BROWSER RPC VERIFICATION · SEPOLIA.BASE.ORG (84532)</div>
            <div class="sec-head">Live <span class="mn">RPC Verified</span> <span class="cb">SVG Proofs</span></div>
          </div>

          <div class="step-card lit-mn" id="s4Card1">
            <div class="step-top"><div class="step-name">1. Card #1 ($ANTc Pioneer · Post-Split)</div><span class="step-pill mn">20.0000 @ 2.0000x</span></div>
            <div class="step-body">Fetched live via <code>StockGiftCardNFT.tokenURI(1)</code>: minted at <code>10</code> raw, live <code>2:1</code> split TX auto-updated SVG on-chain to <code>20.0000 shares</code> at <code>2.0000x</code>!</div>
          </div>

          <div class="step-card" id="s4Card2">
            <div class="step-top"><div class="step-name">2. Card #3 ($SNDKc · Redeemed Stub)</div><span class="step-pill am">0 WEI RESIDUAL</span></div>
            <div class="step-body"><code>2.5</code> raw × <code>8x</code> = <code>20.0000 shares</code> unwrapped cleanly (<code>totalLocked = 0</code>), transforming NFT #3 live on-chain into <code>REDEEMED - SOULBOUND STUB</code>.</div>
          </div>

          <div class="step-card" id="s4Card3">
            <div class="step-top"><div class="step-name">3. Non-US ClubPolicyGate Live Revert</div><span class="step-pill cr">0xda7925d6 PASS</span></div>
            <div class="step-body">Browser <code>eth_call</code> to <code>ClubPolicyGate</code> confirms US address <code>0x...5555</code> permanently reverts with exact selector <code>0xda7925d6</code> (<code>UsJurisdictionBlocked()</code>).</div>
          </div>
        </div>

        <div class="browser-frame">
          <div class="browser-bar">
            <div class="mac-dots"><span class="d1"></span><span class="d2"></span><span class="d3"></span></div>
            <div class="url-pill">{html.escape(LIVE_WEB_URL)}#proof — Live Base Sepolia RPC Verified</div>
            <div class="url-tag mn">LIVE RPC VERIFIED · 3 ON-CHAIN SVGS</div>
          </div>
          <div class="browser-viewport">
            <img id="imgProof" src="{to_data_uri(captures['web_sepolia_proof'])}" alt="Live Base Sepolia Proof Explorer with LIVE RPC VERIFIED badge and 3 real Base64 SVG cards" />
          </div>
          <div class="browser-footer mn">
            <span>✓ Queried sepolia.base.org Live: tokenURI(1..3) Base64 SVGs + ClubPolicyGate 0xda7925d6 PASS</span>
            <span>BASE SEPOLIA 84532</span>
          </div>
        </div>
      </div>
    </div>

    <!-- SCENE 5: VERIFIED BASESCAN 34-TX LEDGER + 34/34 FOUNDRY & 12/12 NODE PROOF SLIDE -->
    <div class="scene" id="scene5">
      <div class="s5-grid">
        <div class="s5-left">
          <div>
            <div class="eyebrow" style="margin-bottom:8px;">LIVE BASE SEPOLIA (84532) · 7 CONTRACTS · {total_txs} CONFIRMED BASESCAN TXS</div>
            <div class="sec-head" style="font-size:31px;">Verified On-Chain <span class="cb">BaseScan Ledger</span></div>
          </div>

          <div class="tx-table">
            <div class="tx-head">
              <div>Stage · Block</div>
              <div>Confirmed Base Sepolia Transaction Proof</div>
              <div style="text-align:right;">Proof</div>
            </div>
            {proof_rows_html}
          </div>
        </div>

        <div class="term-box">
          <div class="term-head">
            <span>forge test -vv &amp;&amp; node --test engine/club.test.mjs</span>
            <span style="color:var(--mint); font-weight:700;">0 WARNINGS · 100% PASS</span>
          </div>
          <div class="term-body">
            <div class="term-cmd">$ cd contracts &amp;&amp; forge test -vv &amp;&amp; node --test ../engine/club.test.mjs</div>
            <div id="termScroll"></div>
          </div>
          <div class="term-foot">
            <div>
              <div class="pass-big">34/34 Foundry · 12/12 Node</div>
              <div class="pass-sub">256-run fuzz + 1,600 stateful invariant calls (0 reverts · exact BigInt parity)</div>
            </div>
            <div class="tx-badge mn">46/46 PASS ✓</div>
          </div>
        </div>
      </div>
    </div>

    <!-- SCENE 6: CLOSING CTA & COMPLIANCE -->
    <div class="scene" id="scene6">
      <div class="s6-wrap">
        <div class="eyebrow">● BASE BUILDER QUEST: STOCKS MAXXING SEASON · TRACK 1: MEME &amp; COMMUNITY ECONOMIES ($61K POOLS)</div>
        <div class="cta-logo-row">
          <div class="cta-icon">SC</div>
          <div class="cta-title">StockClub</div>
        </div>
        <div class="cta-sub">
          100% On-Chain Dynamic SVG B20 Stock Gift Cards, Split-Fair Holder Clubs &amp; Anti-Whale Conviction Polls on Base
        </div>
        <div class="cta-chips">
          <div class="cta-chip mn">✓ 34/34 Foundry (0 Warnings · 1,600 Invariant Calls)</div>
          <div class="cta-chip">✓ 12/12 Node BigInt Parity Tests</div>
          <div class="cta-chip vl">✓ 7 Contracts · 34 Base Sepolia TXs ($0 Mainnet)</div>
          <div class="cta-chip cr">✓ Zero Token Launch · US Blocked (0xda7925d6)</div>
        </div>
        <div class="cta-links">
          <div class="link-card">
            <div class="link-lbl">Live Holographic Gift Studio</div>
            <div class="link-url">{html.escape(LIVE_WEB_URL)}</div>
          </div>
          <div class="link-card">
            <div class="link-lbl">Open-Source GitHub Repo</div>
            <div class="link-url">{html.escape(GITHUB_URL)}</div>
          </div>
          <div class="link-card">
            <div class="link-lbl">Live StockGiftCardNFT (Sepolia 84532)</div>
            <div class="link-url">{html.escape(GIFT_SCAN_SHORT)}</div>
          </div>
        </div>
        <div class="cta-compliance">
          NON-US TESTNET COMPLIANCE: Read-Only Base Mainnet (8453) Telemetry + Base Sepolia (84532) Testnet Protocol · US Reverts UsJurisdictionBlocked() · No Token Launch
        </div>
      </div>
    </div>
  </div>

  <!-- Bottom 1-Line Subtitle Ribbon -->
  <div class="sub-bar">
    <div class="sub-pill" id="subPill">{captions[0][2]}</div>
  </div>

<script>
const CFG = {json.dumps(stage_cfg)};
const TEST_LINES = [
  {{ t: 'pass', s: '[PASS] test_PolicyGate_FlagUsAddressIsPermanent() &amp; UsReverts()' }},
  {{ t: 'pass', s: '[PASS] test_B20Equity_ApplyMultiplierScalesEffectiveBalance()' }},
  {{ t: 'pass', s: '[PASS] test_GiftCard_TokenUriEmitsValidBase64JsonAndSvg()' }},
  {{ t: 'pass', s: '[PASS] test_GiftCard_SvgLiveUpdatesOnCorporateSplitMultiplier()' }},
  {{ t: 'pass', s: '[PASS] test_GiftCard_RedeemReturnsExactCollateralAndSoulboundStub()' }},
  {{ t: 'pass', s: '[PASS] test_GiftCard_RedeemedStubTransferRevertsSoulbound()' }},
  {{ t: 'pass', s: '[PASS] test_GiftCard_RejectsXmlJsonInjectionInDedication()' }},
  {{ t: 'pass', s: '[PASS] test_ClubHub_Split2xAnd8xPreserveExactEconomicUsdAndTier()' }},
  {{ t: 'pass', s: '[PASS] test_ClubHub_UnredeemedGiftCardCountsTowardConviction()' }},
  {{ t: 'pass', s: '[PASS] test_ClubHub_PerkClaimRequiresTierAndBlocksDoubleClaim()' }},
  {{ t: 'pass', s: '[PASS] test_ClubHub_SqrtVotingPreventsWhaleCapture()' }},
  {{ t: 'pass', s: '[PASS] testFuzz_GiftCard_MintRedeemZeroWeiLeak (256 runs)' }},
  {{ t: 'pass', s: '[PASS] testFuzz_SplitInvariance_2xAnd8xNeverChangeTier (256 runs)' }},
  {{ t: 'pass', s: '[PASS] testFuzz_SqrtVotePower_MonotonicAndCapped (256 runs)' }},
  {{ t: 'pass', s: '[PASS] invariant_GiftCardCollateralExactConservation (1,600 calls)' }},
  {{ t: 'pass', s: '[PASS] invariant_UsAddressNeverBecomesEligible (0 reverts)' }},
  {{ t: 'pass', s: '[PASS] club.test.mjs: 12/12 PASS (Solidity BigInt + SVG + Feed parity)' }},
  {{ t: 'ok',   s: 'Foundry: 34 passed; 0 failed (0 warnings) · Node Parity: 12/12 PASS' }},
];
document.getElementById('termScroll').innerHTML = TEST_LINES.map(l =>
  l.t === 'ok'
    ? `<div class="t-line"><span class="t-ok">${{l.s}}</span></div>`
    : `<div class="t-line"><span class="t-pass">✓</span> ${{l.s}}</div>`
).join('');

function clamp(v, a, b) {{ return Math.max(a, Math.min(b, v)); }}
function smooth(x) {{ const c = clamp(x, 0, 1); return c * c * (3 - 2 * c); }}

window.renderFrame = function(t) {{
  document.getElementById('progFill').style.width = `${{clamp((t / CFG.total) * 100, 0, 100).toFixed(3)}}%`;
  document.getElementById('liveDot').style.opacity = (0.62 + 0.38 * Math.sin(t * 4.5)).toFixed(3);

  const B = CFG.boundaries;
  let sIdx = 0;
  for (let i = B.length - 1; i >= 0; i--) {{
    if (t >= B[i]) {{ sIdx = i; break; }}
  }}
  for (let i = 0; i < 6; i++) {{
    document.getElementById(`ch${{i+1}}`).className = 'ch-pill' + (i === sIdx ? ' active' : (i < sIdx ? ' done' : ''));
    document.getElementById(`scene${{i+1}}`).style.opacity = (i === sIdx) ? '1' : '0';
  }}

  let cap = CFG.captions[CFG.captions.length - 1][2];
  for (const [a, b, h] of CFG.captions) {{
    if (t >= a && t < b) {{ cap = h; break; }}
  }}
  const sub = document.getElementById('subPill');
  if (sub._last !== cap) {{ sub.innerHTML = cap; sub._last = cap; }}

  // Scene 1 subtle Ken Burns zoom on live StockClub Hero
  if (sIdx === 0) {{
    const p = clamp(t / Math.max(B[1], 1), 0, 1);
    document.getElementById('imgHero').style.transform = `scale(${{(1.0 + p * 0.025).toFixed(4)}})`;
  }}

  // Scene 2 crossfade: Active $SPCXc Orbit Club 2:1 Split -> $SNDKc 8.00x Redeemed Soulbound Stub
  if (sIdx === 1) {{
    const dur = B[2] - B[1];
    const lt = t - B[1];
    const p1End = dur * 0.54;
    const iLive = document.getElementById('imgStudioLive');
    const iStub = document.getElementById('imgStudioStub');
    const url = document.getElementById('s2Url');
    const tag = document.getElementById('s2Tag');
    const call = document.getElementById('s2Callout');
    const callTxt = document.getElementById('s2CalloutText');
    const callBdg = document.getElementById('s2CalloutBadge');
    const c1 = document.getElementById('s2Card1');
    const c2 = document.getElementById('s2Card2');
    const c3 = document.getElementById('s2Card3');

    if (lt < p1End) {{
      const p = clamp(lt / p1End, 0, 1);
      iLive.style.opacity = '1'; iLive.style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
      iStub.style.opacity = '0';
      if (p < 0.48) {{
        c1.className = 'step-card lit-cb'; c2.className = 'step-card'; c3.className = 'step-card';
      }} else {{
        c1.className = 'step-card'; c2.className = 'step-card lit-vl'; c3.className = 'step-card';
      }}
      url.textContent = '{LIVE_WEB_URL}#studio — $SPCXc Orbit Club Foil (2:1 Split Live)';
      tag.className = 'url-tag cb'; tag.textContent = 'ORBIT CLUB · 2:1 SPLIT LIVE';
      call.className = 'browser-footer';
      callTxt.textContent = '$SPCXc Orbit Club Foil: 10 raw × 2:1 Split = 20.0000 shares live on-chain';
      callBdg.textContent = 'ZERO IPFS';
    }} else {{
      const f = smooth((lt - p1End) / 0.45);
      const p = clamp((lt - p1End) / Math.max(dur - p1End, 1), 0, 1);
      iLive.style.opacity = (1 - f).toFixed(3);
      iStub.style.opacity = f.toFixed(3); iStub.style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
      c1.className = 'step-card'; c2.className = 'step-card'; c3.className = 'step-card lit-am';
      url.textContent = '{LIVE_WEB_URL}#studio — $SNDKc (8.00x) Redeemed Soulbound Stub';
      tag.className = 'url-tag am'; tag.textContent = 'SNDKc 8.00x · SOULBOUND STUB';
      call.className = 'browser-footer am';
      callTxt.textContent = '$SNDKc 8.00x Unwrapped Cleanly (0 wei leak) -> Permanent Soulbound Commemorative Stub';
      callBdg.textContent = '0 WEI LEAK';
    }}
  }}

  // Scene 3 crossfade: 4 Holder Clubs + Anti-Whale Sqrt -> Base Mainnet Feed -> Split-Fairness Simulator
  if (sIdx === 2) {{
    const dur = B[3] - B[2];
    const lt = t - B[2];
    const p1End = dur * 0.40;
    const p2End = dur * 0.64;
    const iC = document.getElementById('imgClubs');
    const iF = document.getElementById('imgFeed');
    const iS = document.getElementById('imgSplitSim');
    const url = document.getElementById('s3Url');
    const tag = document.getElementById('s3Tag');
    const call = document.getElementById('s3Callout');
    const callTxt = document.getElementById('s3CalloutText');
    const callBdg = document.getElementById('s3CalloutBadge');
    const c1 = document.getElementById('s3Card1');
    const c2 = document.getElementById('s3Card2');
    const c3 = document.getElementById('s3Card3');

    if (lt < p1End) {{
      const p = clamp(lt / p1End, 0, 1);
      iC.style.opacity = '1'; iC.style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
      iF.style.opacity = '0'; iS.style.opacity = '0';
      c1.className = 'step-card lit-vl'; c2.className = 'step-card'; c3.className = 'step-card';
      url.textContent = '{LIVE_WEB_URL}#clubs — Holder Clubs & Capped Sqrt Polls';
      tag.className = 'url-tag'; tag.textContent = '4 LIVE CLUBS · SQRT POLL';
      call.className = 'browser-footer vl';
      callTxt.textContent = 'Community Sovereignty Wins: 30 × $100 Holders (30,000) Outvote $1,000,000 Whale (25,000)';
      callBdg.textContent = 'ANTI-WHALE PROOF';
    }} else if (lt < p2End) {{
      const f = smooth((lt - p1End) / 0.45);
      const p = clamp((lt - p1End) / (p2End - p1End), 0, 1);
      iC.style.opacity = (1 - f).toFixed(3);
      iF.style.opacity = f.toFixed(3); iF.style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
      iS.style.opacity = '0';
      c1.className = 'step-card'; c2.className = 'step-card lit-cb'; c3.className = 'step-card';
      url.textContent = '{LIVE_WEB_URL}#clubs — Live Base Mainnet B20 Community Feed';
      tag.className = 'url-tag cb'; tag.textContent = '435 B20 · 14 NAV · 13 MULT';
      call.className = 'browser-footer';
      callTxt.textContent = 'Live Read-Only Base Mainnet Telemetry: SNDKc 8.00x · SANc 1.0106x · NVDAc 1.0005x · ANTc · SPCXc';
      callBdg.textContent = 'BASE 8453 LIVE';
    }} else {{
      const f = smooth((lt - p2End) / 0.45);
      const p = clamp((lt - p2End) / Math.max(dur - p2End, 1), 0, 1);
      iC.style.opacity = '0';
      iF.style.opacity = (1 - f).toFixed(3);
      iS.style.opacity = f.toFixed(3); iS.style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
      c1.className = 'step-card'; c2.className = 'step-card'; c3.className = 'step-card lit-mn';
      url.textContent = '{LIVE_WEB_URL}#simulator — Split-Fairness Tier Simulator (8:1 Split)';
      tag.className = 'url-tag mn'; tag.textContent = '$3,865.60 WHALE INVARIANT';
      call.className = 'browser-footer mn';
      callTxt.textContent = '8:1 Split Proof: StockClub Holds $3,865.60 Whale Invariant · Naive App Drops -88% (Kicked Out)';
      callBdg.textContent = '0% TIER DRIFT';
    }}
  }}

  // Scene 4: Live Base Sepolia Proof Explorer (progressive card highlights + subtle zoom)
  if (sIdx === 3) {{
    const dur = B[4] - B[3];
    const lt = t - B[3];
    const p = clamp(lt / Math.max(dur, 1), 0, 1);
    document.getElementById('imgProof').style.transform = `scale(${{(1.0 + p * 0.024).toFixed(4)}})`;
    const c1 = document.getElementById('s4Card1');
    const c2 = document.getElementById('s4Card2');
    const c3 = document.getElementById('s4Card3');
    if (p < 0.42) {{
      c1.className = 'step-card lit-mn'; c2.className = 'step-card'; c3.className = 'step-card';
    }} else if (p < 0.72) {{
      c1.className = 'step-card'; c2.className = 'step-card lit-am'; c3.className = 'step-card';
    }} else {{
      c1.className = 'step-card'; c2.className = 'step-card'; c3.className = 'step-card lit-cr';
    }}
  }}

  // Scene 5: BaseScan 34-TX Ledger highlight + Foundry 34/34 & Node 12/12 progressive reveal
  if (sIdx === 4) {{
    const dur = B[5] - B[4];
    const lt = clamp((t - B[4]) / Math.max(dur, 1), 0, 0.999);
    const activeRow = Math.min(CFG.proofCount, Math.floor(lt * CFG.proofCount) + 1);
    for (let i = 1; i <= CFG.proofCount; i++) {{
      const el = document.getElementById(`txRow${{i}}`);
      if (el) el.className = 'tx-row' + (i === activeRow ? ' active' : '');
    }}
    const nodes = document.getElementById('termScroll').children;
    const vis = Math.min(nodes.length, Math.max(7, Math.floor(7 + lt * (nodes.length - 6))));
    for (let i = 0; i < nodes.length; i++) {{
      nodes[i].style.opacity = i < vis ? '1' : '0.25';
    }}
  }}
}};
</script>
</body>
</html>
"""
    stage_path = BUILD_DIR / "stage.html"
    stage_path.write_text(html_doc, encoding="utf-8")
    return stage_path


async def render_stage_to_mp4(stage_path: Path, timeline: dict[str, Any], preview_only: bool = False) -> None:
    """Render stage.html frames via pure-Python CDP into FFmpeg H.264/AAC MP4."""
    total_frames = int(timeline["total_frames"])
    master_wav = timeline["master_wav"]
    stage_url = stage_path.resolve().as_uri()
    scenes = timeline["scenes"]
    s1, s2, s3, s4, s5, s6 = scenes

    async with CDPBrowser(1920, 1080) as br:
        await br.set_viewport(1920, 1080, 1.0)
        await br.navigate(stage_url, wait_sec=1.2)
        await br.eval_js("document.fonts.ready", await_promise=True)

        if preview_only:
            QA_DIR.mkdir(parents=True, exist_ok=True)
            sample_times = [
                0.0,
                s2["scene_start"] + (s2["scene_end"] - s2["scene_start"]) * 0.25,  # Studio Live ($SPCXc)
                s2["scene_start"] + (s2["scene_end"] - s2["scene_start"]) * 0.78,  # Studio Stub ($SNDKc)
                s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.18,  # 4 Holder Clubs + Sqrt
                s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.52,  # Base Mainnet Feed
                s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.84,  # Split-Fairness Sim
                s4["scene_start"] + (s4["scene_end"] - s4["scene_start"]) * 0.50,  # Live Sepolia RPC Verified
                s5["scene_start"] + (s5["scene_end"] - s5["scene_start"]) * 0.65,  # 34 TXs + 34/34 Foundry
                s6["scene_start"] + (s6["scene_end"] - s6["scene_start"]) * 0.50,  # Closing CTA
            ]
            from PIL import Image

            thumbs: list[Path] = []
            for idx, sec in enumerate(sample_times, 1):
                await br.eval_js(f"window.renderFrame({sec:.3f})")
                p = QA_DIR / f"preview_{idx}.png"
                p.write_bytes(await br.screenshot_bytes("png"))
                thumbs.append(p)
            sheet = Image.new("RGB", (640 * 3, 360 * 3), (7, 10, 20))
            for i, tp in enumerate(thumbs):
                im = Image.open(tp).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
                sheet.paste(im, ((i % 3) * 640, (i // 3) * 360))
                im.close()
            sheet.save(QA_DIR / "preview_sheet.jpg", quality=92)
            print(f"[preview] Wrote 9 preview PNGs + preview_sheet.jpg to {QA_DIR}", flush=True)
            return

        DEMO_DIR.mkdir(parents=True, exist_ok=True)
        ff_cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "warning",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            master_wav,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "high",
            "-level",
            "4.1",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_range",
            "tv",
            "-r",
            str(FPS),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-shortest",
            str(OUT_MP4),
        ]
        ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
        assert ff.stdin is not None
        t0 = time.time()
        try:
            for f in range(total_frames):
                sec = f / FPS
                await br.eval_js(f"window.renderFrame({sec:.6f})")
                frame_bytes = await br.screenshot_bytes("jpeg", quality=92)
                ff.stdin.write(frame_bytes)
                if f % 300 == 0 or f == total_frames - 1:
                    el = time.time() - t0
                    pct = (f + 1) / total_frames * 100.0
                    print(f"  [render] frame {f + 1}/{total_frames} ({pct:.1f}%) in {el:.1f}s", flush=True)
        finally:
            ff.stdin.close()
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}")
        print(f"[render] COMPLETE: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024 * 1024):.2f} MiB)", flush=True)


def run_qa(timeline: dict[str, Any]) -> dict[str, Any]:
    """Run Gate 3 QA: ffprobe sync, ebur128 loudness, filesize < 40 MB, true Frame 0, and 3x3 contact sheet."""
    QA_DIR.mkdir(parents=True, exist_ok=True)
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(OUT_MP4)],
            text=True,
        )
    )
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    v_dur = float(v_stream.get("duration") or probe["format"]["duration"])
    a_dur = float(a_stream.get("duration") or probe["format"]["duration"])
    sync_diff = abs(v_dur - a_dur)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)

    eb = subprocess.run(
        ["ffmpeg", "-i", str(OUT_MP4), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    i_match = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", eb.stderr)
    tp_match = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", eb.stderr)
    lufs = float(i_match[-1]) if i_match else float("nan")
    peak_dbfs = float(tp_match[-1]) if tp_match else float("nan")

    # True encoded Frame 0
    frame0_path = QA_DIR / "frame0_real_encoded.jpg"
    subprocess.check_call(
        ["ffmpeg", "-y", "-v", "error", "-i", str(OUT_MP4), "-frames:v", "1", "-q:v", "2", str(frame0_path)]
    )

    # 3x3 Contact Sheet covering all 6 scenes + every interactive capture
    cs_path = QA_DIR / "contact_sheet.jpg"
    scenes = timeline["scenes"]
    s1, s2, s3, s4, s5, s6 = scenes
    sample_times = [
        0.04,
        s2["scene_start"] + (s2["scene_end"] - s2["scene_start"]) * 0.25,
        s2["scene_start"] + (s2["scene_end"] - s2["scene_start"]) * 0.78,
        s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.18,
        s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.52,
        s3["scene_start"] + (s3["scene_end"] - s3["scene_start"]) * 0.84,
        s4["scene_start"] + (s4["scene_end"] - s4["scene_start"]) * 0.50,
        s5["scene_start"] + (s5["scene_end"] - s5["scene_start"]) * 0.65,
        s6["scene_start"] + (s6["scene_end"] - s6["scene_start"]) * 0.50,
    ]
    thumbs: list[Path] = []
    for idx, ts in enumerate(sample_times, 1):
        ts_clamped = max(0.0, min(v_dur - 0.1, ts))
        tp = QA_DIR / f"_cs_{idx}.jpg"
        subprocess.check_call(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                f"{ts_clamped:.3f}",
                "-i",
                str(OUT_MP4),
                "-frames:v",
                "1",
                "-vf",
                "scale=640:360",
                "-q:v",
                "2",
                str(tp),
            ]
        )
        thumbs.append(tp)

    from PIL import Image

    sheet = Image.new("RGB", (640 * 3, 360 * 3), (7, 10, 20))
    for i, tp in enumerate(thumbs):
        im = Image.open(tp)
        sheet.paste(im, ((i % 3) * 640, (i // 3) * 360))
        im.close()
        tp.unlink(missing_ok=True)
    sheet.save(cs_path, quality=92)

    qa = {
        "mp4": str(OUT_MP4),
        "size_mib": round(size_mb, 2),
        "size_bytes": OUT_MP4.stat().st_size,
        "width": int(v_stream["width"]),
        "height": int(v_stream["height"]),
        "fps": v_stream.get("r_frame_rate"),
        "v_codec": v_stream.get("codec_name"),
        "a_codec": a_stream.get("codec_name"),
        "sample_rate": int(a_stream.get("sample_rate", 0)),
        "video_dur": round(v_dur, 4),
        "audio_dur": round(a_dur, 4),
        "sync_diff": round(sync_diff, 4),
        "lufs": lufs,
        "peak_dbfs": peak_dbfs,
        "frame0": str(frame0_path),
        "contact_sheet": str(cs_path),
        "pass": (
            int(v_stream["width"]) == 1920
            and int(v_stream["height"]) == 1080
            and 75.0 <= v_dur <= 95.0
            and sync_diff <= 0.05
            and (-14.5 <= lufs <= -13.5)
            and (peak_dbfs <= -1.0)
            and size_mb < 40.0
        ),
    }
    (QA_DIR / "qa_report.json").write_text(json.dumps(qa, indent=2), encoding="utf-8")
    print("[qa] REPORT:", json.dumps(qa, indent=2), flush=True)
    if not qa["pass"]:
        raise RuntimeError(f"Gate 3 QA FAILED: {qa}")
    return qa


async def main() -> None:
    parser = argparse.ArgumentParser(description="Build StockClub 90s broadcast demo MP4.")
    parser.add_argument("--preview", action="store_true", help="Capture + TTS + 9 preview PNGs only.")
    parser.add_argument("--skip-asr", action="store_true", help="Skip faster-whisper ASR audit.")
    parser.add_argument("--reuse-assets", action="store_true", help="Reuse existing captures & audio for fast stage rebuild.")
    parser.add_argument("--reuse-captures", action="store_true", help="Reuse existing captures while regenerating audio.")
    args = parser.parse_args()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    pdata = load_project_data()

    cap_files = {
        "web_hero": CAP_DIR / "web_hero.png",
        "web_studio_live": CAP_DIR / "web_studio_live.png",
        "web_studio_stub": CAP_DIR / "web_studio_stub.png",
        "web_clubs": CAP_DIR / "web_clubs.png",
        "web_feed": CAP_DIR / "web_feed.png",
        "web_split_sim": CAP_DIR / "web_split_sim.png",
        "web_sepolia_proof": CAP_DIR / "web_sepolia_proof.png",
    }
    if (args.reuse_assets or args.reuse_captures) and all(p.exists() for p in cap_files.values()):
        print("[capture] Reusing existing captures.", flush=True)
        captures = cap_files
    else:
        captures = await capture_live_webapp()

    tl_path = AUDIO_DIR / "timeline.json"
    if args.reuse_assets and tl_path.exists() and (AUDIO_DIR / "master_audio.wav").exists():
        print("[audio] Reusing existing timeline & master_audio.wav.", flush=True)
        timeline = json.loads(tl_path.read_text(encoding="utf-8"))
    else:
        beats = build_narration_beats()
        timeline = await synthesize_voice(beats, run_asr=not args.skip_asr)

    stage_path = build_stage_html(pdata, timeline, captures)
    await render_stage_to_mp4(stage_path, timeline, preview_only=args.preview)
    if not args.preview:
        run_qa(timeline)


if __name__ == "__main__":
    asyncio.run(main())
