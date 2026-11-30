# StockClub — Base Builder Quest: Stocks Maxxing Season Submission Package

## Form Fields (Track 1: Meme and Community Economies)

- **Project Name:** `StockClub`
- **Track:** `Track 1 — Meme and Community Economies`
- **Does your project have a token?:** `No`
- **Live Demo URL:** `https://ngominhtam1998.github.io/stockclub/`
- **90-Second 1080p Broadcast Demo Video (`1920x1080 @ 30fps`, `94.57s`, `34.83 MiB`, `-14.0 LUFS`):**
  - **Direct MP4 (GitHub Release `v1.0.0`):** `https://github.com/ngominhtam1998/stockclub/releases/download/v1.0.0/stockclub_demo_90s.mp4`
  - **GitHub Release Page:** `https://github.com/ngominhtam1998/stockclub/releases/tag/v1.0.0`
- **GitHub Repository:** `https://github.com/ngominhtam1998/stockclub`
- **Network / Compliance:** Read-only Base Mainnet (`8453`) Coinbase B20 & Chainlink NAV telemetry + Base Sepolia (`84532`) testnet execution gated by permanent on-chain Non-US `ClubPolicyGate` (`UsJurisdictionBlocked()`). Real-money trading is NOT enabled for US users.

### One-Line Tagline (<= 100 chars)
> 100% on-chain dynamic SVG B20 Stock Gift Cards & split-fair Holder Clubs with anti-whale polls on Base.

### Project Description (Copy-Paste Ready)
**StockClub** brings consumer collectibles and community culture to Coinbase's **Base B20 tokenized stocks** (`$ANTc`, `$SPCXc`, `$NVDAc`, `$SNDKc`, `$TSLAc`, `$MSTRc`, `$SANc`, and 435 live Base Mainnet B20 equities) — **with zero token launch required**, combining three official Track 1 ideas into one cohesive on-chain app:

1. **Giftable Stock Collectibles (`StockGiftCardNFT.sol`):** Members lock B20 equity + a custom dedication note + a collectible foil edition (`Pioneer`, `Split Survivor`, `Orbit Club`, `Diamond Bull`) to mint a **100% on-chain Base64 SVG ERC-721 Gift Card** (zero IPFS). Because Base B20 tokens update an on-chain `multiplier` on corporate actions (`$SNDKc` is live at `8.00x`, `$SANc` at `1.0106x`, `$NVDAc` at `1.000538x`), each gift card's SVG **dynamically updates normalized economic shares (`raw * multiplier / 1e18`) live on-chain**! Recipients can display the card (which still counts toward Holder Club tiers!) or unwrap it cleanly (`redeemGiftCard`) with **`0 wei` leak**, converting the NFT into a **Soulbound Redeemed Commemorative Stub**.
2. **Multiplier-Fair Holder Clubs with Real Perks (`ConvictionClubHub.sol`):** Ticker-specific clubs (`$ANTc AI Pioneers`, `$NVDAc Compute Cartel`, `$SPCXc Orbit Club`, `$SNDKc 8x Split Survivors`) compute membership tiers (`Observer` / `Holder` / `Whale` / `Diamond Hands`) strictly on **multiplier-normalized economic holdings** (`rawUnits * multiplier / 1e18 * navUsd`), proving that `2:1` and `8:1` stock splits NEVER demote honest holders or fake upgrades. Includes 1-claim-per-member anti-sybil **Club Perk Passes**, **Capped Square-Root Conviction Votes** (`min(25_000, floor(sqrt(economicUsd8 / 1e4)))` so 30 everyday `$100` holders outvote a `$1,000,000` whale), and a live **Club vs Club TVL & Gift-Activity Leaderboard**.
3. **Local-First Stock Community App & Non-US Compliance:** Zero-backend static consumer app with holographic 3D SVG card preview, instant `.svg` export, URL-hash shareable gift links, live Base Mainnet B20 telemetry (`435` stocks + `14` Chainlink NAV feeds), and one-click live browser RPC verification against Base Sepolia (`tokenURI(1..3)` + `ClubPolicyGate` `0xda7925d6` `UsJurisdictionBlocked()` revert proof).

### On-Chain Proof Highlights (Base Sepolia `84532`)
- **7 deployed contracts, 34 confirmed live TXs** (`0.00007077 ETH` total testnet gas, `$0.00` mainnet spend).
- **Live On-Chain SVG Gift Card #1 (`$ANTc Pioneer`)** on `StockGiftCardNFT` (`0x26c234c34282d1247e035eef476be32e5c686855`): minted with `10.0000` raw `$ANTc`, then live `2:1` split TX (`0x30a442bd6252...`) auto-updated `tokenURI(1)` SVG on-chain to **`20.0000 shares`** at **`2.0000x`** while preserving the member's **`$3,865.60` `Whale` tier** and unlocking **Whale Perk #1** post-split!
- **Zero-Leak Redemption Proof:** Gift Card #3 (`$SNDKc`, `2.5 raw x 8x = 20.0000 shares`) redeemed via TX `0xdbc421959c7d...` with **`0 wei` residual** (`totalLockedByEquity(SNDKc) = 0`), transforming NFT #3 live on-chain into `REDEEMED - SOULBOUND STUB`.
- **Non-US Gate Proof:** `ClubPolicyGate` (`0xe01fb41bc604cf17d79335818ee2f03024cb5de0`) permanently blocked US test address `0x0000000000000000000000000000000000005555`, verified live via `eth_call` returning exact revert selector `0xda7925d6` (`UsJurisdictionBlocked()`).
- **Automated Verification:** **34/34 Foundry tests PASS** (0 warnings, `256`-run fuzzing + `64x25` stateful invariants with `0` reverts) + **12/12 Node engine parity tests PASS**.

---

## X (Twitter) Launch Post Copy

> Just shipped **StockClub** for Base Stocks Maxxing Season (Track 1: Meme & Community Economies) on @buildonbase — zero token launch, 100% on-chain fun!
>
> Turn Base B20 stocks (`$ANTc`, `$SPCXc`, `$NVDAc`, `$SNDKc 8x`) into:
> - **100% on-chain dynamic SVG Gift Cards** whose shares auto-update through splits & dividends — and turn into **Soulbound Commemorative Stubs** on redeem (`0 wei` leak!)
> - **Split-Fair Holder Clubs & Perk Passes** where 2:1 & 8:1 splits never kick honest holders out
> - **Anti-Whale Capped Sqrt Conviction Votes** (30 everyday `$100` holders outvote a `$1M` whale!)
> - **Live Base Sepolia proof** (7 contracts, 34 TXs, permanent Non-US `ClubPolicyGate`) + live read-only Base Mainnet telemetry across 435 B20 stocks & 14 Chainlink NAV feeds!
>
> Try the holographic Gift Card Studio & verify live `tokenURI(1)` straight from Base Sepolia RPC:
> https://ngominhtam1998.github.io/stockclub/
> Code: https://github.com/ngominhtam1998/stockclub
>
> *(Non-US testnet demo; Base Mainnet read-only telemetry only. No US real-money trading.)*

---

## 90-Second Broadcast Demo Video (Published & Gate-3 QA Verified)

- **Direct MP4 Download (GitHub Release `v1.0.0`):** https://github.com/ngominhtam1998/stockclub/releases/download/v1.0.0/stockclub_demo_90s.mp4
- **Release Page:** https://github.com/ngominhtam1998/stockclub/releases/tag/v1.0.0
- **Broadcast Specs:** `1920x1080 @ 30fps` (`H.264 High / yuv420p bt709`), `AAC 48kHz stereo` (`192 kbps`), `94.57s` duration, `34.83 MiB` (`< 40 MB` X native ready), `0.0000s` A/V sync delta, `-14.0 LUFS` integrated loudness, `-1.4 dBFS` true peak.
- **Reproducible Generator:** [`demo_video/build_demo_video.py`](demo_video/build_demo_video.py) (`$0.00` local headless Chrome CDP + FREE Microsoft Edge TTS `en-US-BrianMultilingualNeural` + `faster-whisper` ASR audit + 2-pass linear FFmpeg `loudnorm`).
- **Gate-3 QA Evidence:** [`demo_video/qa/frame0_real_encoded.jpg`](demo_video/qa/frame0_real_encoded.jpg) · [`demo_video/qa/contact_sheet.jpg`](demo_video/qa/contact_sheet.jpg) · [`demo_video/qa/qa_report.json`](demo_video/qa/qa_report.json)

### Chapter Breakdown (94.6s)
- **0:00–0:19 — `01 · B20 Gifts`:** Bright Frame 0 hook introducing StockClub (`zero token launch`, `435` live Base Mainnet B20 stocks, `14` Chainlink NAV feeds, `13` corporate-action multipliers like `SNDKc 8.00x` & `SANc 1.0106x`) + live `ngominhtam1998.github.io/stockclub/` hero and live Base Sepolia `StockGiftCardNFT.tokenURI(1)` holographic card (`$ANTc`, `20.0000 shares @ 2.0000x`).
- **0:19–0:33 — `02 · Card Studio`:** Interactive Giftable B20 Stock Card Studio showcasing `$SPCXc` (`Orbit Club` foil, `2:1 Split` live preview -> `20.0000 shares`, zero IPFS) transitioning into `$SNDKc` (`8.00x Split Survivor` foil) unwrapped with `0 wei` leak into a `REDEEMED - SOULBOUND STUB`.
- **0:33–0:55 — `03 · Holder Clubs`:** 4 Live Base Sepolia Holder Clubs (`$ANTc AI Pioneers`, `$NVDAc Compute Cartel`, `$SPCXc Orbit Club`, `$SNDKc 8x Split Survivors`), Anti-Whale Capped Sqrt Voting proof (`30 × $100` holders = `30,000` outvoting a `$1,000,000` whale capped at `25,000`), live Base Mainnet B20 Community Feed, and Split-Fairness Tier Simulator proving an `8:1` split keeps exact `$3,865.60` & `Whale` tier invariant (`6,217` vote power) while naive apps cut value `-88%` and demote members.
- **0:55–1:12 — `04 · Live Sepolia`:** Live Base Sepolia Proof Explorer after clicking **Re-Fetch Live from `sepolia.base.org`** — green `LIVE RPC VERIFIED at Base Sepolia Block #65,648,974!` badge + all 3 REAL on-chain Base64 SVG `tokenURI()` cards rendered live from `StockGiftCardNFT` + `ClubPolicyGate` live `0xda7925d6` (`UsJurisdictionBlocked()`) revert proof.
- **1:12–1:24 — `05 · Audits & TXs`:** Verified BaseScan Sepolia 34-TX ledger + `34/34` Foundry (`0` warnings, `256`-run fuzz + `1,600` stateful invariant calls, `0` reverts) & `12/12` Node BigInt parity test proof slide (`46/46 PASS`).
- **1:24–1:35 — `06 · Launch Links`:** Closing CTA with live interactive studio URL, MIT GitHub repository, live Base Sepolia `StockGiftCardNFT` BaseScan address, and Non-US testnet compliance disclosure.
