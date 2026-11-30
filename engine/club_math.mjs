// Pure BigInt B20 StockClub math matching ConvictionClubHub.sol & StockGiftCardNFT.sol bit-for-bit.

export const MULTIPLIER_SCALE = 10n ** 18n;
export const USD_SCALE = 10n ** 8n;

export const HOLDER_MIN_USD8 = 100n * USD_SCALE;
export const WHALE_MIN_USD8 = 2500n * USD_SCALE;
export const DIAMOND_MIN_USD8 = 10000n * USD_SCALE;
export const MAX_VOTE_POWER = 25000n;

export const EDITIONS = [
  {
    id: 0,
    key: "Pioneer",
    label: "PIONEER",
    c1: "#0B102E",
    c2: "#1D4ED8",
    c3: "#7C3AED",
    accent: "#38BDF8",
  },
  {
    id: 1,
    key: "SplitSurvivor",
    label: "SPLIT SURVIVOR",
    c1: "#1C092F",
    c2: "#A21CAF",
    c3: "#F97316",
    accent: "#FDE047",
  },
  {
    id: 2,
    key: "OrbitClub",
    label: "ORBIT CLUB",
    c1: "#060A1E",
    c2: "#1E1B4B",
    c3: "#0891B2",
    accent: "#22D3EE",
  },
  {
    id: 3,
    key: "DiamondBull",
    label: "DIAMOND BULL",
    c1: "#071A24",
    c2: "#0F766E",
    c3: "#4F46E5",
    accent: "#5EEAD4",
  },
];

export function effectiveUnits8(rawUnits8, multiplier18) {
  return (BigInt(rawUnits8) * BigInt(multiplier18)) / MULTIPLIER_SCALE;
}

export function economicUsd8(rawUnits8, multiplier18, navUsd8) {
  const eff = effectiveUnits8(rawUnits8, multiplier18);
  return (eff * BigInt(navUsd8)) / USD_SCALE;
}

export function tierForEconomicUsd8(econUsd8) {
  const v = BigInt(econUsd8);
  if (v >= DIAMOND_MIN_USD8) return "DiamondHands";
  if (v >= WHALE_MIN_USD8) return "Whale";
  if (v >= HOLDER_MIN_USD8) return "Holder";
  return "Observer";
}

export function bigIntSqrt(x) {
  const n = BigInt(x);
  if (n < 0n) throw new Error("negative sqrt");
  if (n === 0n) return 0n;
  let z = (n + 1n) / 2n;
  let y = n;
  while (z < y) {
    y = z;
    z = (n / z + z) / 2n;
  }
  return y;
}

export function computeVotePower(econUsd8) {
  const v = BigInt(econUsd8);
  if (v < USD_SCALE) return 0n;
  if (v >= 62500n * USD_SCALE) return MAX_VOTE_POWER;
  const p = bigIntSqrt(v / 10000n);
  return p > MAX_VOTE_POWER ? MAX_VOTE_POWER : p;
}

export function simulateSplitImpact({ rawUnits8, multiplier18, navUsd8, splitFactor }) {
  const raw = BigInt(rawUnits8);
  const multBefore = BigInt(multiplier18);
  const navBefore = BigInt(navUsd8);
  const k = BigInt(splitFactor);
  if (k <= 0n) throw new Error("splitFactor must be > 0");

  const multAfter = multBefore * k;
  const navAfter = navBefore / k;

  const effBefore = effectiveUnits8(raw, multBefore);
  const effAfter = effectiveUnits8(raw, multAfter);
  const usdBefore = economicUsd8(raw, multBefore, navBefore);
  const usdAfter = economicUsd8(raw, multAfter, navAfter);

  // What a naive non-B20-aware app computes (raw units * post-split NAV)
  const naiveBrokenUsd8 = (raw * navAfter) / USD_SCALE;

  return {
    before: {
      multiplier18: multBefore,
      navUsd8: navBefore,
      effectiveUnits8: effBefore,
      economicUsd8: usdBefore,
      tier: tierForEconomicUsd8(usdBefore),
      votePower: computeVotePower(usdBefore),
    },
    after: {
      multiplier18: multAfter,
      navUsd8: navAfter,
      effectiveUnits8: effAfter,
      economicUsd8: usdAfter,
      tier: tierForEconomicUsd8(usdAfter),
      votePower: computeVotePower(usdAfter),
    },
    naiveBroken: {
      economicUsd8: naiveBrokenUsd8,
      tier: tierForEconomicUsd8(naiveBrokenUsd8),
      votePower: computeVotePower(naiveBrokenUsd8),
    },
    tierPreserved: tierForEconomicUsd8(usdBefore) === tierForEconomicUsd8(usdAfter),
    usdPreserved: usdBefore === usdAfter,
  };
}

export function validateDedication(str) {
  if (typeof str !== "string") return false;
  const bytes = new TextEncoder().encode(str);
  if (bytes.length > 64) return false;
  for (const ch of bytes) {
    if (ch < 0x20 || ch > 0x7e) return false;
    if (ch === 0x3c || ch === 0x3e || ch === 0x22 || ch === 0x26 || ch === 0x5c || ch === 0x27) {
      return false;
    }
  }
  return true;
}

export function isNonUsJurisdiction(countryCode) {
  if (typeof countryCode !== "string") return false;
  const clean = countryCode.trim().toUpperCase();
  if (!/^[A-Z]{2}$/.test(clean)) return false;
  return clean !== "US";
}

export function formatScaled(value, scaleDecimals, showDecimals = 4) {
  const v = BigInt(value);
  const unit = 10n ** BigInt(scaleDecimals);
  const whole = v / unit;
  if (showDecimals === 0) return whole.toString();
  const frac = (v % unit) / 10n ** BigInt(scaleDecimals - showDecimals);
  return `${whole.toString()}.${frac.toString().padStart(showDecimals, "0")}`;
}

export function renderCardSvgPreview({
  tokenId = 1,
  symbol = "ANTc",
  effectiveShares8 = 1000000000n,
  multiplier18 = MULTIPLIER_SCALE,
  edition = 0,
  redeemed = false,
  dedication = "Gifted on Base via StockClub",
}) {
  if (!validateDedication(dedication)) {
    throw new Error("Invalid dedication note");
  }
  const ed = EDITIONS[Number(edition) % EDITIONS.length];
  const effStr = formatScaled(effectiveShares8, 8, 4);
  const multStr = formatScaled(multiplier18, 18, 4);
  const statusText = redeemed ? "REDEEMED - SOULBOUND STUB" : "ACTIVE GIFT - REDEEMABLE";
  const statusColor = redeemed ? "#FBBF24" : "#34D399";
  const note = dedication.length === 0 ? "Gifted on Base via StockClub" : dedication;

  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 260" width="420" height="260">` +
    `<defs>` +
    `<linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">` +
    `<stop offset="0%" stop-color="${ed.c1}"/>` +
    `<stop offset="55%" stop-color="${ed.c2}"/>` +
    `<stop offset="100%" stop-color="${ed.c3}"/>` +
    `</linearGradient>` +
    `<linearGradient id="foil" x1="0%" y1="0%" x2="100%" y2="0%">` +
    `<stop offset="0%" stop-color="${ed.accent}" stop-opacity="0.35"/>` +
    `<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.12"/>` +
    `<stop offset="100%" stop-color="${ed.accent}" stop-opacity="0.45"/>` +
    `</linearGradient>` +
    `</defs>` +
    `<rect width="420" height="260" rx="22" fill="url(#bg)"/>` +
    `<rect x="8" y="8" width="404" height="244" rx="16" fill="none" stroke="url(#foil)" stroke-width="2"/>` +
    `<circle cx="366" cy="48" r="56" fill="${ed.accent}" fill-opacity="0.14"/>` +
    `<circle cx="52" cy="222" r="46" fill="#FFFFFF" fill-opacity="0.06"/>` +
    `<text x="24" y="34" fill="#E2E8F0" font-family="monospace" font-size="11" font-weight="700" letter-spacing="1.6">STOCKCLUB // BASE B20</text>` +
    `<rect x="256" y="18" width="140" height="22" rx="11" fill="#0B1120" fill-opacity="0.58" stroke="${ed.accent}" stroke-opacity="0.7"/>` +
    `<text x="326" y="33" text-anchor="middle" fill="${ed.accent}" font-family="sans-serif" font-size="10" font-weight="700">${ed.label}</text>` +
    `<text x="24" y="88" fill="#FFFFFF" font-family="sans-serif" font-size="34" font-weight="800">$${symbol}</text>` +
    `<text x="24" y="122" fill="${ed.accent}" font-family="monospace" font-size="22" font-weight="700">${effStr} shares</text>` +
    `<text x="24" y="142" fill="#CBD5E1" font-family="monospace" font-size="11">LIVE B20 MULTIPLIER: ${multStr}x</text>` +
    `<rect x="24" y="158" width="372" height="44" rx="10" fill="#090D1F" fill-opacity="0.52" stroke="#FFFFFF" stroke-opacity="0.14"/>` +
    `<text x="36" y="185" fill="#F8FAFC" font-family="sans-serif" font-size="13">&quot;${note}&quot;</text>` +
    `<rect x="24" y="216" width="248" height="24" rx="12" fill="#090D1F" fill-opacity="0.65" stroke="${statusColor}" stroke-opacity="0.75"/>` +
    `<circle cx="40" cy="228" r="4.5" fill="${statusColor}"/>` +
    `<text x="52" y="232" fill="${statusColor}" font-family="monospace" font-size="10" font-weight="700">${statusText}</text>` +
    `<text x="396" y="232" text-anchor="end" fill="#E2E8F0" font-family="monospace" font-size="12" font-weight="700">#${tokenId}</text>` +
    `</svg>`
  );
}
