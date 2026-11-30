import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  MULTIPLIER_SCALE,
  USD_SCALE,
  MAX_VOTE_POWER,
  effectiveUnits8,
  economicUsd8,
  tierForEconomicUsd8,
  bigIntSqrt,
  computeVotePower,
  simulateSplitImpact,
  validateDedication,
  isNonUsJurisdiction,
  formatScaled,
  renderCardSvgPreview,
} from "./club_math.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const FEED_PATH = resolve(__dirname, "../web/data/community_feed.json");

test("1. effectiveUnits8 scales raw 8-decimal units by 18-decimal B20 multiplier", () => {
  assert.equal(effectiveUnits8(50n * USD_SCALE, 8n * MULTIPLIER_SCALE), 400n * USD_SCALE);
  assert.equal(effectiveUnits8(10n * USD_SCALE, 1000537939576369400n), 1000537939n);
});

test("2. economicUsd8 matches ConvictionClubHub.memberEconomicUsd8 exact vector", () => {
  // 30 ANTc at $96.64 = $2,899.20
  assert.equal(economicUsd8(30n * USD_SCALE, MULTIPLIER_SCALE, 96_64000000n), 2899_20000000n);
  // 5 raw SNDKc * 8x = 40 effective shares * $91.76 = $3,670.40
  assert.equal(economicUsd8(5n * USD_SCALE, 8n * MULTIPLIER_SCALE, 91_76000000n), 3670_40000000n);
});

test("3. tierForEconomicUsd8 matches Solidity boundaries bit-for-bit", () => {
  assert.equal(tierForEconomicUsd8(0n), "Observer");
  assert.equal(tierForEconomicUsd8(99_99999999n), "Observer");
  assert.equal(tierForEconomicUsd8(100_00000000n), "Holder");
  assert.equal(tierForEconomicUsd8(2499_99999999n), "Holder");
  assert.equal(tierForEconomicUsd8(2500_00000000n), "Whale");
  assert.equal(tierForEconomicUsd8(9999_99999999n), "Whale");
  assert.equal(tierForEconomicUsd8(10000_00000000n), "DiamondHands");
});

test("4. 2:1 and 8:1 stock splits preserve exact economic USD & tier (while naive apps break)", () => {
  const split2x = simulateSplitImpact({
    rawUnits8: 30n * USD_SCALE,
    multiplier18: MULTIPLIER_SCALE,
    navUsd8: 96_64000000n,
    splitFactor: 2n,
  });
  assert.equal(split2x.before.tier, "Whale");
  assert.equal(split2x.after.tier, "Whale");
  assert.equal(split2x.usdPreserved, true);
  assert.equal(split2x.tierPreserved, true);
  assert.equal(split2x.after.effectiveUnits8, 60n * USD_SCALE);
  // Naive app sees raw 30 * $48.32 = $1,449.60 and wrongly demotes Whale -> Holder!
  assert.equal(split2x.naiveBroken.tier, "Holder");

  const split8x = simulateSplitImpact({
    rawUnits8: 30n * USD_SCALE,
    multiplier18: MULTIPLIER_SCALE,
    navUsd8: 96_64000000n,
    splitFactor: 8n,
  });
  assert.equal(split8x.usdPreserved, true);
  assert.equal(split8x.tierPreserved, true);
  assert.equal(split8x.after.effectiveUnits8, 240n * USD_SCALE);
  assert.equal(split8x.naiveBroken.tier, "Holder");
});

test("5. Dividend-reinvestment multiplier bumps (SANc 1.0106x) grow economic value cleanly", () => {
  const before = economicUsd8(100n * USD_SCALE, MULTIPLIER_SCALE, 10_00000000n);
  const after = economicUsd8(100n * USD_SCALE, 1_010571080000000000n, 10_00000000n);
  assert.ok(after > before);
  assert.equal(after - before, 10_57108000n);
});

test("6. bigIntSqrt matches Solidity Babylonian integer sqrt on boundary vectors", () => {
  assert.equal(bigIntSqrt(0n), 0n);
  assert.equal(bigIntSqrt(1n), 1n);
  assert.equal(bigIntSqrt(2n), 1n);
  assert.equal(bigIntSqrt(9999n), 99n);
  assert.equal(bigIntSqrt(10000n), 100n);
  assert.equal(bigIntSqrt(9664000n), 3108n);
  assert.equal(bigIntSqrt(625000000n), 25000n);
});

test("7. computeVotePower parity with ConvictionClubHub.sol & anti-whale capture proof", () => {
  assert.equal(computeVotePower(0n), 0n);
  assert.equal(computeVotePower(99_999999n), 0n); // < $1
  assert.equal(computeVotePower(1_00000000n), 100n); // $1 -> 100
  assert.equal(computeVotePower(100_00000000n), 1000n); // $100 -> 1,000
  assert.equal(computeVotePower(966_40000000n), 3108n); // matches Solidity test_ClubHub_VoteUpdateDoesNotInflateTotals!
  assert.equal(computeVotePower(10000_00000000n), 10000n); // $10,000 -> 10,000
  assert.equal(computeVotePower(1_000_000_00000000n), MAX_VOTE_POWER); // $1M whale capped at 25,000

  // 30 regular $100 community holders (30,000) outvote 1 $1,000,000 mega-whale (25,000)
  const communityPower = 30n * computeVotePower(100_00000000n);
  const megaWhalePower = computeVotePower(1_000_000_00000000n);
  assert.ok(communityPower > megaWhalePower);
});

test("8. validateDedication enforces ASCII safety & 64-byte limit matching Solidity", () => {
  assert.equal(validateDedication("Welcome to AI Pioneers on Base!"), true);
  assert.equal(validateDedication(""), true);
  assert.equal(validateDedication("<script>alert(1)</script>"), false);
  assert.equal(validateDedication('bad "quote"'), false);
  assert.equal(validateDedication("bad & amp"), false);
  assert.equal(validateDedication("bad \\ slash"), false);
  assert.equal(validateDedication("a".repeat(65)), false);
});

test("9. renderCardSvgPreview generates valid SVG with live ticker, multiplier, edition & status", () => {
  const svg = renderCardSvgPreview({
    tokenId: 7,
    symbol: "SNDKc",
    effectiveShares8: 80n * USD_SCALE,
    multiplier18: 8n * MULTIPLIER_SCALE,
    edition: 1,
    redeemed: false,
    dedication: "8x Split Survivor!",
  });
  assert.ok(svg.startsWith("<svg "));
  assert.ok(svg.endsWith("</svg>"));
  assert.ok(svg.includes("$SNDKc"));
  assert.ok(svg.includes("80.0000 shares"));
  assert.ok(svg.includes("8.0000x"));
  assert.ok(svg.includes("SPLIT SURVIVOR"));
  assert.ok(svg.includes("8x Split Survivor!"));
  assert.ok(svg.includes("ACTIVE GIFT - REDEEMABLE"));
});

test("10. isNonUsJurisdiction strictly rejects US and invalid codes", () => {
  assert.equal(isNonUsJurisdiction("US"), false);
  assert.equal(isNonUsJurisdiction("us"), false);
  assert.equal(isNonUsJurisdiction(" US "), false);
  assert.equal(isNonUsJurisdiction(""), false);
  assert.equal(isNonUsJurisdiction("USA"), false);
  assert.equal(isNonUsJurisdiction("SG"), true);
  assert.equal(isNonUsJurisdiction("VN"), true);
  assert.equal(isNonUsJurisdiction("JP"), true);
});

test("11. formatScaled formats fixed-point balances identically to ClubSvgLib.formatScaled", () => {
  assert.equal(formatScaled(10_00000000n, 8, 4), "10.0000");
  assert.equal(formatScaled(1_010571080000000000n, 18, 4), "1.0105");
  assert.equal(formatScaled(8_000000000000000000n, 18, 4), "8.0000");
  assert.equal(formatScaled(25_50000000n, 8, 4), "25.5000");
});

test("12. Live Base Mainnet community_feed.json contains real B20 stocks & Chainlink NAVs", () => {
  const feed = JSON.parse(readFileSync(FEED_PATH, "utf8"));
  assert.ok(feed.stats.totalB20Stocks >= 400, "Expected 400+ Base Mainnet B20 stocks");
  assert.ok(feed.stats.activeChainlinkNavFeeds >= 10, "Expected 10+ live Chainlink NAV feeds");
  assert.ok(feed.stats.corporateActionAdjustedStocks >= 5, "Expected corporate-action adjusted stocks");

  const symbols = new Set(feed.featuredClubs.map((c) => c.symbol));
  for (const req of ["ANTc", "SPCXc", "NVDAc", "SNDKc", "TSLAc", "MSTRc", "SANc"]) {
    assert.ok(symbols.has(req), `Missing featured club ${req}`);
  }

  const antc = feed.featuredClubs.find((c) => c.symbol === "ANTc");
  const sndkc = feed.featuredClubs.find((c) => c.symbol === "SNDKc");
  const sanc = feed.featuredClubs.find((c) => c.symbol === "SANc");
  assert.ok(antc.chainlinkNav.navUsd > 1, "ANTc live Chainlink NAV > $1");
  assert.equal(sndkc.multiplier, 8, "SNDKc live 8x multiplier");
  assert.ok(sanc.multiplier > 1.01, "SANc live >1.01x dividend multiplier");
});
