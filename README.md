# StockClub — Giftable B20 Stock Collectibles & Multiplier-Fair Holder Clubs on Base

> **Base Builder Quest: Stocks Maxxing Season — Track 1: `Meme and Community Economies`**  
> **Live App:** https://ngominhtam1998.github.io/stockclub/  
> **Live Contracts (Base Sepolia `84532`):** See [`DEPLOYMENTS.md`](./DEPLOYMENTS.md) (7 contracts, 34 confirmed TXs, live on-chain dynamic SVG `tokenURI`s)  
> **Token Launch:** None (`Does your project have a token?: No`)

## Non-US Compliance & Testnet Notice

Base Mainnet (`chainId: 8453`) integration is **strictly read-only telemetry** (harvesting the live Coinbase B20 tokenized stocks catalog & Base Mainnet Chainlink NAV feeds). All Gift Cards, Holder Clubs, Conviction Polls, and Perk Passes run strictly on **Base Sepolia (`chainId: 84532`)** with an on-chain `ClubPolicyGate` that **permanently blocks US addresses** (`UsJurisdictionBlocked()`). Real-money trading is **not** enabled for US users.

---

## Why StockClub?

Most crypto stock apps treat tokenized equities like sterile brokerage rows. Meanwhile, real consumer equity culture — gifting friends a piece of Anthropic (`$ANTc`) or SpaceX (`$SPCXc`), rallying inside `$SNDKc 8x Split Survivors`, or voting on company conviction — breaks immediately when built naively on top of Coinbase **B20** tokenized stocks:

1. **Stock Splits & Dividends Break Naive Clubs:** Base Mainnet's B20 equities (`decimals = 8`) adjust an on-chain `multiplier` (`1e18` scale) during stock splits (like `$SNDKc` at **`8.00x`**) and reinvested dividends (like `$SANc` at **`1.0106x`**, `$NVDAc` at **`1.000538x`**). A naive app multiplying raw token balance by post-split share price wrongly demotes honest holders out of their clubs.
2. **Stock Gifts Should Be Collectible & Self-Updating:** Locking B20 equity inside an ERC-721 shouldn't go stale when a `2:1` or `8:1` split happens, and unwrapping the gift shouldn't erase the memory of who gifted it.
3. **Community Polls Shouldn't Be Whale-Captured:** Linear token-weighted polls let one `$1,000,000` whale drown out dozens of everyday community holders.

**StockClub solves all three cleanly on-chain — zero token launch required:**

- **`StockGiftCardNFT.sol` (100% On-Chain Dynamic SVG ERC-721):** Lock any B20 equity + custom ASCII dedication note + foil edition (`Pioneer`, `Split Survivor`, `Orbit Club`, `Diamond Bull`) to mint a zero-IPFS collectible gift card. Its on-chain `tokenURI(tokenId)` Base64 SVG **live-updates** normalized economic shares (`raw * multiplier / 1e18`) whenever a split or dividend hits. Redeeming returns exact locked collateral (`0 wei` leak) and converts the card into a **Soulbound Redeemed Commemorative Stub**.
- **`ConvictionClubHub.sol` (Multiplier-Fair Holder Clubs, Perks & Anti-Whale Polls):** Computes member tiers (`Observer` / `Holder >= $100` / `Whale >= $2,500` / `DiamondHands >= $10,000`) strictly on **multiplier-normalized economic holdings** (combining wallet B20 + unredeemed Gift Cards seamlessly with zero gap on redeem). Supports 1-claim-per-member tier-gated **Club Perk Passes**, **Capped Square-Root Conviction Votes** (`power = min(25_000, floor(sqrt(economicUsd8 / 1e4)))` so 30 × `$100` holders outvote one `$1,000,000` whale!), and a live **Club vs Club Leaderboard**.
- **`ClubPolicyGate.sol` (Permanent Non-US Gate):** Permanently blocks US addresses on-chain (`UsJurisdictionBlocked()`, selector `0xda7925d6`) across minting, gifting, transfers, club joins, perk claims, and votes.

---

## Architecture

```text
stockclub-base/
├── contracts/
│   ├── src/
│   │   ├── ClubPolicyGate.sol      # Permanent Non-US compliance gate
│   │   ├── B20ClubEquity.sol       # B20-compliant testnet equity (8 dec, 1e18 multiplier)
│   │   ├── ClubSvgLib.sol          # Zero-dep Base64 + live dynamic SVG card renderer
│   │   ├── StockGiftCardNFT.sol    # On-chain SVG ERC-721 Gift Card + Soulbound Stub
│   │   └── ConvictionClubHub.sol   # Split-fair Holder Clubs, Perks, Capped Sqrt Votes
│   ├── test/StockClub.t.sol        # 34 Foundry tests (30 unit + 3x256 fuzz + 2 invariants)
│   └── script/DeployAndProve.s.sol # Base Sepolia deploy + 34 live proof TXs
├── engine/
│   ├── club_math.mjs               # Bit-for-bit BigInt JS/Solidity math parity
│   ├── fetch_community_feed.mjs    # Live Base Mainnet B20 + 14 Chainlink NAV fetcher
│   ├── verify_sepolia_proof.mjs    # Live Base Sepolia RPC verifier & proof packager
│   └── club.test.mjs               # 12 Node tests (zero npm dependencies)
├── web/                            # Static consumer UI deployed to GitHub Pages
│   ├── index.html
│   ├── styles.css
│   ├── app.js                      # Holographic Card Studio, Split Sim & Live RPC Proof
│   └── data/
│       ├── community_feed.json     # 435 live Base Mainnet B20 stocks + 14 Chainlink NAVs
│       └── sepolia_proof.json      # Live Base Sepolia SVGs, 34 TXs & compliance proofs
├── DEPLOYMENTS.md                  # Full Base Sepolia contract table, SVG & 34 TX hashes
└── SUBMISSION.md                   # Base Stocks Maxxing Track 1 submission & demo script
```

---

## Live Verification & Test Results

| Verification Layer | Result | Command |
| :--- | :--- | :--- |
| **Foundry Build (`solc 0.8.24` + `forge-lint`)** | **0 warnings, 0 errors** | `cd contracts && forge build --force` |
| **Foundry Unit + Fuzz (`256` runs) + Invariants (`64x25`)** | **34 / 34 PASS** (1,600 invariant calls, 0 reverts) | `cd contracts && forge test -vv` |
| **Node B20 Engine & Math Parity** | **12 / 12 PASS** (zero npm deps) | `node --test engine/club.test.mjs` |
| **Live Base Mainnet Telemetry** | **435 B20 stocks, 14 live Chainlink NAVs, 13 corporate-action multipliers** | `node engine/fetch_community_feed.mjs` |
| **Live Base Sepolia (`84532`) Proof Run** | **7 contracts, 34 confirmed TXs, `0.00007077 ETH` testnet gas (`$0.00` cost)** | `node engine/verify_sepolia_proof.mjs` |

### Live Base Sepolia Contracts (`chainId 84532`)

- `ClubPolicyGate`: [`0xe01fb41bc604cf17d79335818ee2f03024cb5de0`](https://sepolia.basescan.org/address/0xe01fb41bc604cf17d79335818ee2f03024cb5de0)
- `StockGiftCardNFT`: [`0x26c234c34282d1247e035eef476be32e5c686855`](https://sepolia.basescan.org/address/0x26c234c34282d1247e035eef476be32e5c686855)
- `ConvictionClubHub`: [`0x0ec06d3884f39f24e63fb8126a7e993a79fbff38`](https://sepolia.basescan.org/address/0x0ec06d3884f39f24e63fb8126a7e993a79fbff38)
- `B20ClubEquity (ANTc)`: [`0x4ac24bf28b6c2311e94356ada295a91b5efba1c4`](https://sepolia.basescan.org/address/0x4ac24bf28b6c2311e94356ada295a91b5efba1c4)
- `B20ClubEquity (NVDAc)`: [`0x68c8e7446b9cef15ea2c594248a0ef8cc466ed87`](https://sepolia.basescan.org/address/0x68c8e7446b9cef15ea2c594248a0ef8cc466ed87)
- `B20ClubEquity (SPCXc)`: [`0xccf656c7ad3d7ea6d95a0d0d4f71b7de6cca1590`](https://sepolia.basescan.org/address/0xccf656c7ad3d7ea6d95a0d0d4f71b7de6cca1590)
- `B20ClubEquity (SNDKc)`: [`0x989d525c5a364523468b7732b83a971dfe0cd9d4`](https://sepolia.basescan.org/address/0x989d525c5a364523468b7732b83a971dfe0cd9d4)

Full transaction table and raw on-chain `tokenURI(1)` SVG output are documented in [`DEPLOYMENTS.md`](./DEPLOYMENTS.md).
