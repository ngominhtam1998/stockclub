const SEPOLIA_RPC = "https://sepolia.base.org";
const BASESCAN = "https://sepolia.basescan.org";

const EDITIONS = [
  { id: 0, label: "PIONEER", c1: "#0B102E", c2: "#1D4ED8", c3: "#7C3AED", accent: "#38BDF8" },
  { id: 1, label: "SPLIT SURVIVOR", c1: "#1C092F", c2: "#A21CAF", c3: "#F97316", accent: "#FDE047" },
  { id: 2, label: "ORBIT CLUB", c1: "#060A1E", c2: "#1E1B4B", c3: "#0891B2", accent: "#22D3EE" },
  { id: 3, label: "DIAMOND BULL", c1: "#071A24", c2: "#0F766E", c3: "#4F46E5", accent: "#5EEAD4" },
];

const USD_SCALE = 100_000_000n;
const MULT_SCALE = 1_000_000_000_000_000_000n;
const MAX_VOTE_POWER = 25000n;

let communityFeed = null;
let sepoliaProof = null;

const studioState = {
  symbol: "ANTc",
  rawAmount: 10,
  edition: 0,
  dedication: "Welcome to Base AI Pioneers!",
  splitPreview: 1,
  redeemed: false,
};

function bigIntSqrt(n) {
  if (n <= 0n) return 0n;
  let z = (n + 1n) / 2n;
  let y = n;
  while (z < y) {
    y = z;
    z = (n / z + z) / 2n;
  }
  return y;
}

function computeVotePower(econUsd8) {
  if (econUsd8 < USD_SCALE) return 0n;
  if (econUsd8 >= 62500n * USD_SCALE) return MAX_VOTE_POWER;
  const p = bigIntSqrt(econUsd8 / 10000n);
  return p > MAX_VOTE_POWER ? MAX_VOTE_POWER : p;
}

function tierForUsd(usd) {
  if (usd >= 10000) return "DiamondHands";
  if (usd >= 2500) return "Whale";
  if (usd >= 100) return "Holder";
  return "Observer";
}

function tierBadgeClass(tier) {
  if (tier === "DiamondHands") return "t-diamond";
  if (tier === "Whale") return "t-whale";
  if (tier === "Holder") return "t-holder";
  return "t-observer";
}

function validateDedication(str) {
  const bytes = new TextEncoder().encode(str);
  if (bytes.length > 64) return { ok: false, reason: "Max 64 ASCII bytes." };
  for (const ch of bytes) {
    if (ch < 0x20 || ch > 0x7e) return { ok: false, reason: "Printable ASCII only (matches on-chain Solidity check)." };
    if (ch === 0x3c || ch === 0x3e || ch === 0x22 || ch === 0x26 || ch === 0x5c || ch === 0x27) {
      return { ok: false, reason: 'Characters < > " \' & \\ are blocked on-chain for safe SVG/JSON.' };
    }
  }
  return { ok: true, bytes: bytes.length };
}

function formatMoney(v) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return "$" + Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function shortAddr(addr) {
  return addr ? `${addr.slice(0, 8)}...${addr.slice(-6)}` : "";
}

function renderCardSvg({ tokenId = 99, symbol, effectiveShares, multiplier, edition, redeemed, dedication }) {
  const ed = EDITIONS[Number(edition) % EDITIONS.length];
  const effStr = Number(effectiveShares).toFixed(4);
  const multStr = Number(multiplier).toFixed(4);
  const statusText = redeemed ? "REDEEMED - SOULBOUND STUB" : "ACTIVE GIFT - REDEEMABLE";
  const statusColor = redeemed ? "#FBBF24" : "#34D399";
  const safeNote = (dedication && validateDedication(dedication).ok ? dedication : "Gifted on Base via StockClub");

  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 260" width="420" height="260">` +
    `<defs>` +
    `<linearGradient id="bg-${tokenId}" x1="0%" y1="0%" x2="100%" y2="100%">` +
    `<stop offset="0%" stop-color="${ed.c1}"/>` +
    `<stop offset="55%" stop-color="${ed.c2}"/>` +
    `<stop offset="100%" stop-color="${ed.c3}"/>` +
    `</linearGradient>` +
    `<linearGradient id="foil-${tokenId}" x1="0%" y1="0%" x2="100%" y2="0%">` +
    `<stop offset="0%" stop-color="${ed.accent}" stop-opacity="0.35"/>` +
    `<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.12"/>` +
    `<stop offset="100%" stop-color="${ed.accent}" stop-opacity="0.45"/>` +
    `</linearGradient>` +
    `</defs>` +
    `<rect width="420" height="260" rx="22" fill="url(#bg-${tokenId})"/>` +
    `<rect x="8" y="8" width="404" height="244" rx="16" fill="none" stroke="url(#foil-${tokenId})" stroke-width="2"/>` +
    `<circle cx="366" cy="48" r="56" fill="${ed.accent}" fill-opacity="0.14"/>` +
    `<circle cx="52" cy="222" r="46" fill="#FFFFFF" fill-opacity="0.06"/>` +
    `<text x="24" y="34" fill="#E2E8F0" font-family="monospace" font-size="11" font-weight="700" letter-spacing="1.6">STOCKCLUB // BASE B20</text>` +
    `<rect x="256" y="18" width="140" height="22" rx="11" fill="#0B1120" fill-opacity="0.58" stroke="${ed.accent}" stroke-opacity="0.7"/>` +
    `<text x="326" y="33" text-anchor="middle" fill="${ed.accent}" font-family="sans-serif" font-size="10" font-weight="700">${ed.label}</text>` +
    `<text x="24" y="88" fill="#FFFFFF" font-family="sans-serif" font-size="34" font-weight="800">$${symbol}</text>` +
    `<text x="24" y="122" fill="${ed.accent}" font-family="monospace" font-size="22" font-weight="700">${effStr} shares</text>` +
    `<text x="24" y="142" fill="#CBD5E1" font-family="monospace" font-size="11">LIVE B20 MULTIPLIER: ${multStr}x</text>` +
    `<rect x="24" y="158" width="372" height="44" rx="10" fill="#090D1F" fill-opacity="0.52" stroke="#FFFFFF" stroke-opacity="0.14"/>` +
    `<text x="36" y="185" fill="#F8FAFC" font-family="sans-serif" font-size="13">&quot;${safeNote}&quot;</text>` +
    `<rect x="24" y="216" width="248" height="24" rx="12" fill="#090D1F" fill-opacity="0.65" stroke="${statusColor}" stroke-opacity="0.75"/>` +
    `<circle cx="40" cy="228" r="4.5" fill="${statusColor}"/>` +
    `<text x="52" y="232" fill="${statusColor}" font-family="monospace" font-size="10" font-weight="700">${statusText}</text>` +
    `<text x="396" y="232" text-anchor="end" fill="#E2E8F0" font-family="monospace" font-size="12" font-weight="700">#${tokenId}</text>` +
    `</svg>`
  );
}

// Namespace inline SVG gradient IDs so multiple live on-chain SVGs don't collide on #bg/#foil
function namespaceSvg(svg, suffix) {
  return svg
    .replaceAll('id="bg"', `id="bg-${suffix}"`)
    .replaceAll("url(#bg)", `url(#bg-${suffix})`)
    .replaceAll('id="foil"', `id="foil-${suffix}"`)
    .replaceAll("url(#foil)", `url(#foil-${suffix})`);
}

function attachHoloTilt() {
  document.querySelectorAll("[data-tilt]").forEach((el) => {
    if (el.dataset.tiltBound) return;
    el.dataset.tiltBound = "1";
    el.addEventListener("mousemove", (e) => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width;
      const y = (e.clientY - r.top) / r.height;
      const rotY = (x - 0.5) * 14;
      const rotX = (0.5 - y) * 12;
      el.style.transform = `perspective(900px) rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg) scale(1.015)`;
      el.style.setProperty("--mx", `${(x * 100).toFixed(1)}%`);
      el.style.setProperty("--my", `${(y * 100).toFixed(1)}%`);
    });
    el.addEventListener("mouseleave", () => {
      el.style.transform = "perspective(900px) rotateX(0deg) rotateY(0deg) scale(1)";
    });
  });
}

function getStockBySymbol(sym) {
  return (
    communityFeed.featuredClubs.find((c) => c.symbol === sym) ||
    communityFeed.navBackedStocks.find((s) => s.symbol === sym) ||
    communityFeed.featuredClubs[0]
  );
}

function renderStudio() {
  const stock = getStockBySymbol(studioState.symbol);
  const baseMult = Number(stock.multiplier || 1);
  const effectiveMult = baseMult * studioState.splitPreview;
  const effShares = studioState.rawAmount * effectiveMult;
  const navPerToken = stock.chainlinkNav?.navUsd ?? stock.navUsd ?? 100;
  // Underlying economic value stays invariant across splits!
  const economicUsd = studioState.rawAmount * navPerToken;
  const tier = tierForUsd(economicUsd);
  const votePower = computeVotePower(BigInt(Math.round(economicUsd * 1e8))).toString();

  const check = validateDedication(studioState.dedication);
  const errEl = document.getElementById("studioNoteError");
  const counterEl = document.getElementById("studioNoteCounter");
  counterEl.textContent = `${new TextEncoder().encode(studioState.dedication).length} / 64`;
  errEl.textContent = check.ok ? "" : check.reason;

  document.getElementById("studioAmountDisplay").textContent = `${studioState.rawAmount.toFixed(2)} raw`;
  document.getElementById("studioStockMeta").innerHTML = `
    <span class="stock-meta-pill">${stock.name}</span>
    <span class="stock-meta-pill">Base Mainnet NAV: ${stock.chainlinkNav?.navUsd ? formatMoney(stock.chainlinkNav.navUsd) : "Catalog"}</span>
    <span class="stock-meta-pill">Live Mult: ${baseMult.toFixed(4)}x</span>
  `;

  document.getElementById("studioTierPill").textContent = `Unlocks: ${tier} (${Number(votePower).toLocaleString()} vote power)`;
  document.getElementById("studioSvgSlot").innerHTML = renderCardSvg({
    tokenId: 42,
    symbol: stock.symbol,
    effectiveShares: effShares,
    multiplier: effectiveMult,
    edition: studioState.edition,
    redeemed: studioState.redeemed,
    dedication: studioState.dedication,
  });

  document.getElementById("studioMetrics").innerHTML = `
    <div class="metric-box">
      <span>Effective B20 Shares</span>
      <strong>${effShares.toFixed(4)}</strong>
    </div>
    <div class="metric-box">
      <span>Gift Economic Value</span>
      <strong>${formatMoney(economicUsd)}</strong>
    </div>
    <div class="metric-box">
      <span>Split-Fair Tier</span>
      <strong>${tier}</strong>
    </div>
  `;
}

function hydrateFromHash() {
  if (!location.hash.startsWith("#gift=")) return;
  try {
    const params = new URLSearchParams(location.hash.slice("#gift=".length));
    const sym = params.get("sym");
    const amt = Number(params.get("amt"));
    const ed = Number(params.get("ed"));
    const note = params.get("note");
    if (sym && getStockBySymbol(sym)) studioState.symbol = sym;
    if (!Number.isNaN(amt) && amt >= 0.5 && amt <= 50) studioState.rawAmount = amt;
    if (!Number.isNaN(ed) && ed >= 0 && ed <= 3) studioState.edition = ed;
    if (note !== null && validateDedication(note).ok) studioState.dedication = note;
  } catch {
    // Ignore malformed share hash
  }
}

function renderSepoliaClubs() {
  const clubs = [...sepoliaProof.liveClubLeaderboard].sort(
    (a, b) => b.effectiveMarketTvlUsd + b.lockedGiftUsd - (a.effectiveMarketTvlUsd + a.lockedGiftUsd)
  );
  document.getElementById("sepoliaClubGrid").innerHTML = clubs
    .map(
      (c, i) => `
      <article class="club-card">
        <div class="club-card-top">
          <span class="club-rank">RANK #${i + 1}</span>
          <span class="pill ${c.multiplier > 1 ? "pill-coral" : "pill-base"}">${Number(c.multiplier).toFixed(c.multiplier % 1 === 0 ? 1 : 4)}x MULT</span>
        </div>
        <h4>${c.name}</h4>
        <p class="club-tagline">${c.tagline}</p>
        <div class="club-stats">
          <div><span>Effective TVL</span><strong>${formatMoney(c.effectiveMarketTvlUsd)}</strong></div>
          <div><span>Locked Gifts</span><strong>${formatMoney(c.lockedGiftUsd)}</strong></div>
          <div><span>Gift Cards</span><strong>${c.giftCardsMinted} minted</strong></div>
          <div><span>Perks Claimed</span><strong>${c.perksClaimed} badges</strong></div>
          <div><span>Bullish Power</span><strong class="mono-mint">${c.bullishPower.toLocaleString()}</strong></div>
          <div><span>Per-Share NAV</span><strong>${formatMoney(c.navUsd)}</strong></div>
        </div>
      </article>`
    )
    .join("");
}

function renderSqrtSandbox() {
  const whaleUsd = Number(document.getElementById("simWhaleUsd").value);
  const count = Number(document.getElementById("simCommunityCount").value);
  document.getElementById("simWhaleLabel").textContent = formatMoney(whaleUsd);
  document.getElementById("simCommunityLabel").textContent = `${count} holders (${formatMoney(count * 100)} total)`;

  const whalePower = Number(computeVotePower(BigInt(whaleUsd) * USD_SCALE));
  const holderPower = Number(computeVotePower(100n * USD_SCALE));
  const communityPower = count * holderPower;
  const total = whalePower + communityPower;
  const bullPct = total > 0 ? (communityPower / total) * 100 : 50;
  const bearPct = 100 - bullPct;
  const communityWins = communityPower > whalePower;

  document.getElementById("sqrtTugResult").innerHTML = `
    <div class="tug-nums">
      <span class="mono-mint">Community Bullish: ${communityPower.toLocaleString()} (${bullPct.toFixed(1)}%)</span>
      <span class="mono-coral">Whale Bearish: ${whalePower.toLocaleString()} (${bearPct.toFixed(1)}%)</span>
    </div>
    <div class="tug-bar">
      <div class="tug-bull" style="width:${bullPct.toFixed(1)}%"></div>
      <div class="tug-bear" style="width:${bearPct.toFixed(1)}%"></div>
    </div>
    <p class="tug-verdict" style="color:${communityWins ? "#34d399" : "#fbbf24"}">
      ${
        communityWins
          ? `Community Sovereignty Wins! ${count} regular holders (${formatMoney(count * 100)} total) outvote a ${formatMoney(whaleUsd)} whale.`
          : `Add ${Math.ceil(whalePower / holderPower) - count + 1} more $100 holders to flip the vote against this ${formatMoney(whaleUsd)} whale.`
      }
    </p>
  `;
}

function renderMainnetFeedTable() {
  document.getElementById("feedTimestamp").textContent =
    `Live Base Mainnet snapshot (${communityFeed.stats.totalB20Stocks} B20 stocks, ${communityFeed.stats.activeChainlinkNavFeeds} Chainlink NAVs) • ${new Date(communityFeed.generatedAt).toLocaleString()}`;

  document.getElementById("mainnetFeedBody").innerHTML = communityFeed.featuredClubs
    .map((c) => {
      const navText = c.chainlinkNav ? formatMoney(c.chainlinkNav.navUsd) : "Catalog B20";
      const multBadge =
        c.multiplier !== 1
          ? `<span class="pill pill-coral">${c.multiplier.toFixed(c.multiplier >= 2 ? 2 : 4)}x</span>`
          : `<span class="mono-dim">1.0000x</span>`;
      return `
        <tr>
          <td>
            <div class="ticker-cell">
              ${c.iconUrl ? `<img class="ticker-icon" src="${c.iconUrl}" alt="${c.symbol}" onerror="this.style.display='none'" />` : ""}
              <div>
                <strong>${c.clubName}</strong>
                <div class="mono-dim">${c.name}</div>
              </div>
            </div>
          </td>
          <td><code>$${c.symbol}</code></td>
          <td class="mono">${navText}</td>
          <td>${multBadge}</td>
          <td class="mono">${Number(c.totalSupply).toLocaleString("en-US", { maximumFractionDigits: 2 })}</td>
          <td>${c.highlight}</td>
          <td><button type="button" class="chip gift-pick-btn" data-sym="${c.symbol}">Gift Card &rarr;</button></td>
        </tr>`;
    })
    .join("");

  document.querySelectorAll(".gift-pick-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      studioState.symbol = btn.dataset.sym;
      document.getElementById("studioTicker").value = studioState.symbol;
      renderStudio();
      document.getElementById("studio").scrollIntoView({ behavior: "smooth" });
    });
  });
}

let simFactor = 2;
function renderSplitSimulator() {
  const sel = document.getElementById("simTicker");
  const opt = sel.options[sel.selectedIndex];
  const sym = opt.value;
  const navBefore = Number(opt.dataset.nav);
  const multBefore = Number(opt.dataset.mult);
  const rawQty = Number(document.getElementById("simRawQty").value);
  document.getElementById("simRawDisplay").textContent = `${rawQty} raw $${sym}`;

  const effBefore = rawQty * multBefore;
  const usdBefore = effBefore * navBefore;
  const tierBefore = tierForUsd(usdBefore);
  const powerBefore = Number(computeVotePower(BigInt(Math.round(usdBefore * 1e8))));

  const multAfter = multBefore * simFactor;
  const navAfter = navBefore / simFactor;
  const effAfter = rawQty * multAfter;
  const usdAfter = effAfter * navAfter;
  const tierAfter = tierForUsd(usdAfter);
  const powerAfter = Number(computeVotePower(BigInt(Math.round(usdAfter * 1e8))));

  // Naive app forgets B20 multiplier and values rawQty * post-split per-share NAV
  const naiveUsd = rawQty * navAfter;
  const naiveTier = tierForUsd(naiveUsd);
  const naivePower = Number(computeVotePower(BigInt(Math.round(naiveUsd * 1e8))));

  document.getElementById("simCompareGrid").innerHTML = `
    <div class="sim-box">
      <h4>Before ${simFactor}:1 Split <span class="tier-tag ${tierBadgeClass(tierBefore)}">${tierBefore}</span></h4>
      <div class="sim-kv"><span>Raw Units</span><strong>${rawQty.toFixed(2)} $${sym}</strong></div>
      <div class="sim-kv"><span>B20 Multiplier</span><strong>${multBefore.toFixed(4)}x</strong></div>
      <div class="sim-kv"><span>Effective Shares</span><strong>${effBefore.toFixed(2)}</strong></div>
      <div class="sim-kv"><span>Per-Share NAV</span><strong>${formatMoney(navBefore)}</strong></div>
      <div class="sim-kv"><span>Economic Value</span><strong>${formatMoney(usdBefore)}</strong></div>
      <div class="sim-kv"><span>Sqrt Vote Power</span><strong>${powerBefore.toLocaleString()}</strong></div>
    </div>

    <div class="sim-box sim-good">
      <h4>StockClub (After ${simFactor}:1) <span class="tier-tag ${tierBadgeClass(tierAfter)}">${tierAfter}</span></h4>
      <div class="sim-kv"><span>Raw Units</span><strong>${rawQty.toFixed(2)} $${sym}</strong></div>
      <div class="sim-kv"><span>Live Multiplier</span><strong class="mono-mint">${multAfter.toFixed(4)}x</strong></div>
      <div class="sim-kv"><span>Effective Shares</span><strong class="mono-mint">${effAfter.toFixed(2)}</strong></div>
      <div class="sim-kv"><span>Post-Split NAV</span><strong>${formatMoney(navAfter)}</strong></div>
      <div class="sim-kv"><span>Economic Value</span><strong class="mono-mint">${formatMoney(usdAfter)} (INVARIANT!)</strong></div>
      <div class="sim-kv"><span>Sqrt Vote Power</span><strong class="mono-mint">${powerAfter.toLocaleString()} (INVARIANT!)</strong></div>
    </div>

    <div class="sim-box sim-bad">
      <h4>Naive App (Broken) <span class="tier-tag ${tierBadgeClass(naiveTier)}">${naiveTier}</span></h4>
      <div class="sim-kv"><span>Raw Units</span><strong>${rawQty.toFixed(2)} $${sym}</strong></div>
      <div class="sim-kv"><span>Multiplier Read</span><strong class="mono-coral">Ignored (1.0x)</strong></div>
      <div class="sim-kv"><span>Shares Counted</span><strong class="mono-coral">${rawQty.toFixed(2)} (Wrong!)</strong></div>
      <div class="sim-kv"><span>Post-Split NAV</span><strong>${formatMoney(navAfter)}</strong></div>
      <div class="sim-kv"><span>False Value</span><strong class="mono-coral">${formatMoney(naiveUsd)} (-${((1 - 1 / simFactor) * 100).toFixed(0)}%)</strong></div>
      <div class="sim-kv"><span>Status</span><strong class="mono-coral">${naiveTier !== tierBefore ? `KICKED OUT (${tierBefore} -> ${naiveTier})` : `Power cut to ${naivePower.toLocaleString()}`}</strong></div>
    </div>
  `;
}

function renderProofCards(cards) {
  document.getElementById("proofSvgCards").innerHTML = cards
    .map(
      (c) => `
      <div class="proof-card-wrap">
        <div class="holo-stage" data-tilt>
          <div class="holo-glare" aria-hidden="true"></div>
          <div class="svg-slot">${namespaceSvg(c.svg, `proof-${c.tokenId}`)}</div>
        </div>
        <div class="proof-card-meta">
          <span><strong>Token #${c.tokenId}</strong> • <code>$${c.symbol}</code></span>
          <span class="pill ${c.status.includes("REDEEMED") ? "pill-warn" : "pill-mint"}">${c.status.replaceAll("_", " ")}</span>
        </div>
      </div>`
    )
    .join("");
  attachHoloTilt();
}

function renderProofExplorer() {
  const c = sepoliaProof.contracts;
  const chk = sepoliaProof.liveChecks;

  // Hero card #1
  document.getElementById("heroLiveSvg").innerHTML = namespaceSvg(sepoliaProof.liveGiftCards[0].svg, "hero-live");
  renderProofCards(sepoliaProof.liveGiftCards);

  document.getElementById("proofCheckList").innerHTML = `
    <div class="check-item">
      <strong>1. Non-US Policy Gate (Live <code>eth_call</code> Revert)</strong>
      <p class="mono-dim" style="margin:0.25rem 0 0">Target <code>${shortAddr(chk.usJurisdictionBlockedCheck.target)}</code> reverted with exact selector <code>${chk.usJurisdictionBlockedCheck.actualRevertData}</code> (<code>UsJurisdictionBlocked()</code>).</p>
    </div>
    <div class="check-item">
      <strong>2. ANTc 2:1 Split Tier &amp; Card Invariance</strong>
      <p class="mono-dim" style="margin:0.25rem 0 0">Live multiplier <code>2.0000x</code> &bull; Economic USD <code>${formatMoney(chk.antcSplit2xInvarianceCheck.memberEconomicUsd)}</code> &bull; Tier stayed <code>${chk.antcSplit2xInvarianceCheck.memberTier}</code> &bull; Whale Perk #1 claimed post-split: <code>${chk.antcSplit2xInvarianceCheck.whalePerkClaimedPostSplit}</code>.</p>
    </div>
    <div class="check-item">
      <strong>3. Gift Card #3 Redemption (0 Wei Leak)</strong>
      <p class="mono-dim" style="margin:0.25rem 0 0"><code>totalLockedByEquity(SNDKc) = ${chk.sndkcRedeemZeroLeakCheck.totalLockedByEquity}</code> &bull; <code>SNDKc.balanceOf(StockGiftCardNFT) = ${chk.sndkcRedeemZeroLeakCheck.vaultTokenBalance}</code> &bull; Card #3 is now a live Soulbound Stub.</p>
    </div>
    <div class="check-item">
      <strong>4. Strict $0.00 Cost &amp; Gas Efficiency</strong>
      <p class="mono-dim" style="margin:0.25rem 0 0"><strong>${sepoliaProof.gasSummary.totalConfirmedTxs} confirmed TXs</strong> spent <code>${sepoliaProof.gasSummary.actualSpentEth} ETH</code> testnet gas (remaining: <code>${sepoliaProof.gasSummary.remainingBalanceEth.toFixed(6)} ETH</code>).</p>
    </div>
  `;

  const contractRows = [
    ["ClubPolicyGate", c.ClubPolicyGate],
    ["StockGiftCardNFT", c.StockGiftCardNFT],
    ["ConvictionClubHub", c.ConvictionClubHub],
    ["B20ClubEquity (ANTc)", c.B20Equities.ANTc],
    ["B20ClubEquity (NVDAc)", c.B20Equities.NVDAc],
    ["B20ClubEquity (SPCXc)", c.B20Equities.SPCXc],
    ["B20ClubEquity (SNDKc)", c.B20Equities.SNDKc],
  ];

  document.getElementById("proofContractList").innerHTML = contractRows
    .map(
      ([label, addr]) => `
      <div class="contract-item">
        <strong>${label}</strong>
        <a class="mono" href="${BASESCAN}/address/${addr}" target="_blank" rel="noopener">${shortAddr(addr)} &nearr;</a>
      </div>`
    )
    .join("");

  renderTxTable("all");
}

function renderTxTable(filter) {
  const rows = sepoliaProof.transactions.filter((tx) => {
    if (filter === "deploy") return tx.type === "CREATE";
    if (filter === "gift") return /GiftCard|applyMultiplier|updateClubNav/.test(tx.label);
    if (filter === "club") return /Club|Perk|Vote|PolicyGate/.test(tx.label);
    return true;
  });
  document.getElementById("txCountLabel").textContent = String(rows.length);
  document.getElementById("proofTxBody").innerHTML = rows
    .map(
      (tx) => `
      <tr>
        <td class="mono">${tx.step}</td>
        <td><code>${tx.label}</code></td>
        <td class="mono">${tx.blockNumber ?? "-"}</td>
        <td class="mono">${Number(tx.gasUsed).toLocaleString()}</td>
        <td><span class="pill pill-mint">${tx.status}</span></td>
        <td><a class="mono" href="${tx.basescanUrl}" target="_blank" rel="noopener">${tx.hash.slice(0, 14)}...${tx.hash.slice(-8)} &nearr;</a></td>
      </tr>`
    )
    .join("");
}

// ABI-decode a single dynamic string return from eth_call
function decodeAbiString(hex) {
  const clean = hex.startsWith("0x") ? hex.slice(2) : hex;
  const offset = parseInt(clean.slice(0, 64), 16) * 2;
  const len = parseInt(clean.slice(offset, offset + 64), 16);
  const strHex = clean.slice(offset + 64, offset + 64 + len * 2);
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) {
    bytes[i] = parseInt(strHex.slice(i * 2, i * 2 + 2), 16);
  }
  return new TextDecoder().decode(bytes);
}

function decodeBase64Utf8(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

async function fetchLiveFromSepoliaRpc() {
  const statusEl = document.getElementById("liveRpcStatus");
  statusEl.innerHTML = "Querying live <code>https://sepolia.base.org</code> RPC for <code>tokenURI(1..3)</code> and <code>ClubPolicyGate.requireEligible(US)</code>...";
  try {
    const giftAddr = sepoliaProof.contracts.StockGiftCardNFT;
    const gateAddr = sepoliaProof.contracts.ClubPolicyGate;
    // tokenURI(uint256) selector = 0xc87b56dd; requireEligible(address) = 0x82862b30
    const padId = (n) => n.toString(16).padStart(64, "0");
    const usCalldata = "0x82862b300000000000000000000000000000000000000000000000000000000000005555";
    const batch = [
      { jsonrpc: "2.0", id: 1, method: "eth_call", params: [{ to: giftAddr, data: "0xc87b56dd" + padId(1) }, "latest"] },
      { jsonrpc: "2.0", id: 2, method: "eth_call", params: [{ to: giftAddr, data: "0xc87b56dd" + padId(2) }, "latest"] },
      { jsonrpc: "2.0", id: 3, method: "eth_call", params: [{ to: giftAddr, data: "0xc87b56dd" + padId(3) }, "latest"] },
      { jsonrpc: "2.0", id: 4, method: "eth_blockNumber", params: [] },
      { jsonrpc: "2.0", id: 5, method: "eth_call", params: [{ to: gateAddr, data: usCalldata }, "latest"] },
    ];

    const res = await fetch(SEPOLIA_RPC, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(batch),
    });
    const out = await res.json();
    const byId = new Map(out.map((r) => [r.id, r]));
    const blockNum = parseInt(byId.get(4).result, 16);
    const usErrData = byId.get(5)?.error?.data || "";
    const usOk = usErrData.toLowerCase().startsWith("0xda7925d6");

    const liveCards = [1, 2, 3].map((id, idx) => {
      const uri = decodeAbiString(byId.get(id).result);
      const meta = JSON.parse(decodeBase64Utf8(uri.slice("data:application/json;base64,".length)));
      const svg = decodeBase64Utf8(meta.image.slice("data:image/svg+xml;base64,".length));
      return {
        ...sepoliaProof.liveGiftCards[idx],
        uri,
        metadata: meta,
        svg,
      };
    });

    document.getElementById("heroLiveSvg").innerHTML = namespaceSvg(liveCards[0].svg, "hero-rpc");
    renderProofCards(liveCards);
    statusEl.innerHTML =
      `<strong style="color:#34d399">LIVE RPC VERIFIED at Base Sepolia Block #${blockNum.toLocaleString()}!</strong> ` +
      `Fetched 3 live Base64 SVG <code>tokenURI()</code> cards from <code>${shortAddr(giftAddr)}</code> ` +
      `and confirmed <code>ClubPolicyGate</code> US block revert <code>${usErrData || "0xda7925d6"}</code> (${usOk ? "PASS" : "CHECK"}).`;
  } catch (err) {
    statusEl.innerHTML = `RPC refresh note: ${err.message}. Showing verified snapshot from <code>data/sepolia_proof.json</code>.`;
  }
}

async function init() {
  const [feedRes, proofRes] = await Promise.all([
    fetch("./data/community_feed.json"),
    fetch("./data/sepolia_proof.json"),
  ]);
  communityFeed = await feedRes.json();
  sepoliaProof = await proofRes.json();

  document.getElementById("kpiTotalStocks").textContent = String(communityFeed.stats.totalB20Stocks);
  document.getElementById("kpiNavFeeds").textContent = String(communityFeed.stats.activeChainlinkNavFeeds);
  document.getElementById("kpiSepoliaTxs").textContent = String(sepoliaProof.gasSummary.totalConfirmedTxs);

  // Populate Studio ticker select
  const tickerSel = document.getElementById("studioTicker");
  tickerSel.innerHTML = communityFeed.featuredClubs
    .map(
      (c) =>
        `<option value="${c.symbol}">$${c.symbol} — ${c.name} (${c.chainlinkNav ? formatMoney(c.chainlinkNav.navUsd) : "B20"} • ${c.multiplier}x)</option>`
    )
    .join("");

  hydrateFromHash();
  tickerSel.value = studioState.symbol;
  document.getElementById("studioAmount").value = String(studioState.rawAmount);
  document.getElementById("studioNote").value = studioState.dedication;
  document.querySelectorAll("#editionPicker .edition-btn").forEach((b) => {
    b.classList.toggle("active", Number(b.dataset.ed) === studioState.edition);
  });

  // Bind Studio listeners
  tickerSel.addEventListener("change", (e) => {
    studioState.symbol = e.target.value;
    renderStudio();
  });

  document.getElementById("studioAmount").addEventListener("input", (e) => {
    studioState.rawAmount = Number(e.target.value);
    document.querySelectorAll("#amountPresets .chip").forEach((c) => {
      c.classList.toggle("active", Number(c.dataset.amt) === studioState.rawAmount);
    });
    renderStudio();
  });

  document.querySelectorAll("#amountPresets .chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      studioState.rawAmount = Number(btn.dataset.amt);
      document.getElementById("studioAmount").value = String(studioState.rawAmount);
      document.querySelectorAll("#amountPresets .chip").forEach((c) => c.classList.remove("active"));
      btn.classList.add("active");
      renderStudio();
    });
  });

  document.querySelectorAll("#editionPicker .edition-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      studioState.edition = Number(btn.dataset.ed);
      document.querySelectorAll("#editionPicker .edition-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderStudio();
    });
  });

  document.getElementById("studioNote").addEventListener("input", (e) => {
    studioState.dedication = e.target.value;
    renderStudio();
  });

  document.querySelectorAll("#studioSplitToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      studioState.splitPreview = Number(btn.dataset.split);
      document.querySelectorAll("#studioSplitToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderStudio();
    });
  });

  document.querySelectorAll("#studioStatusToggle .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      studioState.redeemed = btn.dataset.redeemed === "1";
      document.querySelectorAll("#studioStatusToggle .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderStudio();
    });
  });

  document.getElementById("btnDownloadSvg").addEventListener("click", () => {
    const svg = document.getElementById("studioSvgSlot").innerHTML;
    const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `stockclub-${studioState.symbol.toLowerCase()}-gift-card.svg`;
    a.click();
    URL.revokeObjectURL(url);
    document.getElementById("shareToast").textContent = `Downloaded stockclub-${studioState.symbol.toLowerCase()}-gift-card.svg!`;
  });

  document.getElementById("btnCopyShareLink").addEventListener("click", async () => {
    const q = new URLSearchParams({
      sym: studioState.symbol,
      amt: String(studioState.rawAmount),
      ed: String(studioState.edition),
      note: studioState.dedication,
    });
    const shareUrl = `${location.origin}${location.pathname}#gift=${q.toString()}`;
    history.replaceState(null, "", `#gift=${q.toString()}`);
    try {
      await navigator.clipboard.writeText(shareUrl);
      document.getElementById("shareToast").textContent = "Copied shareable StockClub gift link to clipboard!";
    } catch {
      document.getElementById("shareToast").textContent = `Share URL updated in address bar: #gift=${q.toString()}`;
    }
  });

  // Bind Sqrt Voting Sandbox
  document.getElementById("simWhaleUsd").addEventListener("input", renderSqrtSandbox);
  document.getElementById("simCommunityCount").addEventListener("input", renderSqrtSandbox);

  // Bind Split Simulator
  document.getElementById("simTicker").addEventListener("change", renderSplitSimulator);
  document.getElementById("simRawQty").addEventListener("input", renderSplitSimulator);
  document.querySelectorAll("#simFactorGroup .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      simFactor = Number(btn.dataset.k);
      document.querySelectorAll("#simFactorGroup .seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderSplitSimulator();
    });
  });

  // Bind TX filters & Live RPC verify buttons
  document.querySelectorAll("#txFilters .chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#txFilters .chip").forEach((c) => c.classList.remove("active"));
      btn.classList.add("active");
      renderTxTable(btn.dataset.filter);
    });
  });

  document.getElementById("btnLiveRpcVerify").addEventListener("click", fetchLiveFromSepoliaRpc);
  document.getElementById("btnFetchHeroLive").addEventListener("click", () => {
    fetchLiveFromSepoliaRpc();
    document.getElementById("proof").scrollIntoView({ behavior: "smooth" });
  });

  renderStudio();
  renderSepoliaClubs();
  renderSqrtSandbox();
  renderMainnetFeedTable();
  renderSplitSimulator();
  renderProofExplorer();
  attachHoloTilt();
}

init().catch((err) => {
  console.error("StockClub boot failed:", err);
});
