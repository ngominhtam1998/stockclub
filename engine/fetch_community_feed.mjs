#!/usr/bin/env node
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUT_PATH = resolve(__dirname, "../web/data/community_feed.json");

const BASE_MAINNET_RPCS = [
  "https://base-rpc.publicnode.com",
  "https://mainnet.base.org",
  "https://1rpc.io/base",
];
const BASE_MAINNET_RPC = BASE_MAINNET_RPCS[0];
const STOCKS_URL = "https://api.coinbase.com/v1/tokenized-stocks";
const NAV_FEEDS_URL = "https://api.coinbase.com/v1/tokenized-stocks/nav-feeds";

const FEATURED_CLUBS = [
  { symbol: "ANTc", clubName: "$ANTc AI Pioneers", edition: 0, vibe: "Frontier AI believers on Base", highlight: "Private AI Pre-IPO Favorite" },
  { symbol: "SPCXc", clubName: "$SPCXc Orbit Club", edition: 2, vibe: "Starship & Mars mission holders", highlight: "Most-Gifted Space Collectible" },
  { symbol: "NVDAc", clubName: "$NVDAc Compute Cartel", edition: 3, vibe: "GPU supercycle & dividend compounders", highlight: "Live Dividend Multiplier (1.0005x)" },
  { symbol: "SNDKc", clubName: "$SNDKc 8x Split Survivors", edition: 1, vibe: "Battle-tested 8:1 split veterans", highlight: "Live 8.00x Split Multiplier" },
  { symbol: "TSLAc", clubName: "$TSLAc Autonomy Guild", edition: 2, vibe: "Robotaxi & Optimus community", highlight: "High-Conviction Consumer Icon" },
  { symbol: "MSTRc", clubName: "$MSTRc Orange Pill Vault", edition: 3, vibe: "Bitcoin treasury equity club", highlight: "Crypto-Native Crossover" },
  { symbol: "CRCLc", clubName: "$CRCLc USDC Builders", edition: 0, vibe: "Onchain dollar infrastructure fans", highlight: "Base Stablecoin Ecosystem" },
  { symbol: "SANc", clubName: "$SANc Dividend Yielders", edition: 1, vibe: "Auto-compounding B20 dividend club", highlight: "Live 1.0106x Dividend Accrual" },
  { symbol: "AAPLc", clubName: "$AAPLc Cupertino Collective", edition: 0, vibe: "Global consumer hardware loyalists", highlight: "Live 1.0005x Multiplier" },
  { symbol: "GMEc", clubName: "$GMEc Diamond Hands Club", edition: 3, vibe: "Original retail community culture", highlight: "Meme Economy Heritage" },
  { symbol: "PLTRc", clubName: "$PLTRc Foundry Syndicate", edition: 2, vibe: "Enterprise AI community bulls", highlight: "High Retail Conviction" },
  { symbol: "HOODc", clubName: "$HOODc NextGen Traders", edition: 0, vibe: "Mobile-first investor community", highlight: "Consumer Fintech Favorite" },
];

async function fetchAllB20Tokens() {
  const all = [];
  let pageToken = "";
  for (let i = 0; i < 12; i++) {
    const url = pageToken ? `${STOCKS_URL}?page_token=${encodeURIComponent(pageToken)}` : STOCKS_URL;
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Coinbase stocks API HTTP ${res.status}`);
    const data = await res.json();
    all.push(...(data.tokens || []));
    pageToken = data.next_page_token || "";
    if (!pageToken) break;
  }
  return all;
}

async function fetchNavFeeds() {
  const res = await fetch(NAV_FEEDS_URL);
  if (!res.ok) throw new Error(`Coinbase nav-feeds API HTTP ${res.status}`);
  const data = await res.json();
  return data.nav_feeds || [];
}

async function readChainlinkNavs(navFeeds) {
  const byId = new Map();
  const CHUNK_SIZE = 5; // 10 JSON-RPC calls per batch to avoid public RPC batch truncation
  for (let offset = 0; offset < navFeeds.length; offset += CHUNK_SIZE) {
    const slice = navFeeds.slice(offset, offset + CHUNK_SIZE);
    const batch = [];
    for (let j = 0; j < slice.length; j++) {
      const idx = offset + j;
      batch.push({
        jsonrpc: "2.0",
        id: idx * 2 + 1,
        method: "eth_call",
        params: [{ to: slice[j].nav_feed_address, data: "0xfeaf968c" }, "latest"], // latestRoundData()
      });
      batch.push({
        jsonrpc: "2.0",
        id: idx * 2 + 2,
        method: "eth_call",
        params: [{ to: slice[j].nav_feed_address, data: "0x313ce567" }, "latest"], // decimals()
      });
    }
    let results = null;
    for (const rpcUrl of BASE_MAINNET_RPCS) {
      try {
        const res = await fetch(rpcUrl, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(batch),
        });
        if (!res.ok) continue;
        const parsed = await res.json();
        if (Array.isArray(parsed)) {
          results = parsed;
          break;
        }
      } catch {}
    }
    if (!results) throw new Error("All Base Mainnet RPCs failed on Chainlink batch");
    for (const r of results) {
      if (r && !r.error && r.result && r.result !== "0x") byId.set(r.id, r.result);
    }
  }

  // Retry any individually dropped Chainlink calls via fallback RPCs
  for (let i = 0; i < navFeeds.length; i++) {
    const f = navFeeds[i];
    for (const [id, sel] of [[i * 2 + 1, "0xfeaf968c"], [i * 2 + 2, "0x313ce567"]]) {
      if (byId.has(id)) continue;
      for (const rpcUrl of BASE_MAINNET_RPCS) {
        try {
          const res = await fetch(rpcUrl, {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "eth_call", params: [{ to: f.nav_feed_address, data: sel }, "latest"] }),
          });
          if (!res.ok) continue;
          const j = await res.json();
          if (j && !j.error && j.result && j.result !== "0x") {
            byId.set(id, j.result);
            break;
          }
        } catch {}
      }
    }
  }

  const out = new Map();
  for (let i = 0; i < navFeeds.length; i++) {
    const f = navFeeds[i];
    const roundHex = byId.get(i * 2 + 1);
    const decHex = byId.get(i * 2 + 2);
    if (!roundHex || roundHex === "0x" || !decHex) continue;

    const decimals = parseInt(decHex, 16);
    const clean = roundHex.slice(2);
    const roundId = BigInt("0x" + clean.slice(0, 64)).toString();
    const answerRaw = BigInt("0x" + clean.slice(64, 128));
    const updatedAt = parseInt(clean.slice(192, 256), 16);
    const navUsd = Number(answerRaw) / 10 ** decimals;

    out.set(f.contract_address.toLowerCase(), {
      navFeedAddress: f.nav_feed_address,
      decimals,
      answerRaw: answerRaw.toString(),
      navUsd: Number(navUsd.toFixed(4)),
      roundId,
      updatedAt,
      updatedAtIso: new Date(updatedAt * 1000).toISOString(),
    });
  }
  return out;
}

export async function buildCommunityFeed() {
  const [tokens, navFeeds] = await Promise.all([fetchAllB20Tokens(), fetchNavFeeds()]);
  const navMap = await readChainlinkNavs(navFeeds);
  const bySymbol = new Map(tokens.map((t) => [t.symbol, t]));

  const nonOneMultipliers = tokens
    .filter((t) => Number(t.multiplier) !== 1)
    .map((t) => ({
      symbol: t.symbol,
      name: t.name,
      contractAddress: t.contract_address,
      multiplier: Number(t.multiplier),
      totalSupply: Number(t.total_supply || 0),
      navUsd: navMap.get(t.contract_address.toLowerCase())?.navUsd ?? null,
    }))
    .sort((a, b) => b.multiplier - a.multiplier);

  const featured = FEATURED_CLUBS.map((meta) => {
    const t = bySymbol.get(meta.symbol);
    if (!t) return null;
    const nav = navMap.get(t.contract_address.toLowerCase()) || null;
    const mult = Number(t.multiplier || 1);
    const supply = Number(t.total_supply || 0);
    const perEconomicShareNavUsd = nav ? Number((nav.navUsd / (mult >= 2 ? mult : 1)).toFixed(4)) : null;
    const impliedSupplyUsd = nav ? Number((supply * nav.navUsd).toFixed(2)) : null;

    return {
      symbol: t.symbol,
      name: t.name,
      clubName: meta.clubName,
      vibe: meta.vibe,
      highlight: meta.highlight,
      defaultEdition: meta.edition,
      contractAddress: t.contract_address,
      iconUrl: t.icon_url || null,
      decimals: t.decimals ?? 8,
      multiplier: mult,
      totalSupply: Number(supply.toFixed(4)),
      firstMintDate: t.first_mint_date || null,
      adgmIsin: t.adgm_isin || null,
      chainlinkNav: nav,
      perEconomicShareNavUsd,
      impliedSupplyUsd,
    };
  }).filter(Boolean);

  // Also expose all 14 live Chainlink NAV-backed stocks for the Gift Card Studio picker
  const allNavBacked = tokens
    .filter((t) => navMap.has(t.contract_address.toLowerCase()))
    .map((t) => {
      const nav = navMap.get(t.contract_address.toLowerCase());
      const mult = Number(t.multiplier || 1);
      return {
        symbol: t.symbol,
        name: t.name,
        contractAddress: t.contract_address,
        iconUrl: t.icon_url || null,
        multiplier: mult,
        totalSupply: Number(t.total_supply || 0),
        navUsd: nav.navUsd,
        perEconomicShareNavUsd: Number((nav.navUsd / (mult >= 2 ? mult : 1)).toFixed(4)),
        navFeedAddress: nav.navFeedAddress,
        updatedAtIso: nav.updatedAtIso,
      };
    })
    .sort((a, b) => b.totalSupply * b.navUsd - a.totalSupply * a.navUsd);

  return {
    generatedAt: new Date().toISOString(),
    source: {
      network: "Base Mainnet (chainId 8453, Read-Only Telemetry)",
      coinbaseApi: STOCKS_URL,
      navFeedsApi: NAV_FEEDS_URL,
      rpc: BASE_MAINNET_RPC,
    },
    complianceNotice:
      "Read-only Base Mainnet B20 telemetry. All StockClub gift cards, holder clubs, and perk passes run strictly on Base Sepolia (chainId 84532) with on-chain Non-US ClubPolicyGate enforcement.",
    stats: {
      totalB20Stocks: tokens.length,
      activeChainlinkNavFeeds: navMap.size,
      corporateActionAdjustedStocks: nonOneMultipliers.length,
      highestMultiplierSymbol: nonOneMultipliers[0]?.symbol || "SNDKc",
      highestMultiplierValue: nonOneMultipliers[0]?.multiplier || 8,
    },
    featuredClubs: featured,
    navBackedStocks: allNavBacked,
    corporateActionHighlights: nonOneMultipliers,
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const feed = await buildCommunityFeed();
  mkdirSync(dirname(OUT_PATH), { recursive: true });
  writeFileSync(OUT_PATH, JSON.stringify(feed, null, 2) + "\n", "utf8");
  console.log(
    `Wrote ${OUT_PATH}: ${feed.stats.totalB20Stocks} B20 stocks, ${feed.stats.activeChainlinkNavFeeds} live Chainlink NAVs, ${feed.stats.corporateActionAdjustedStocks} corporate-action adjusted stocks.`
  );
}
