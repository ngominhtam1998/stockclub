# StockClub — Base Builder Quest: Stocks Maxxing Season Submission Package

## Form Fields (Track 1: Meme and Community Economies)

- **Project Name:** `StockClub`
- **Track:** `Track 1 — Meme and Community Economies`
- **Does your project have a token?:** `No`
- **Live Demo URL:** `https://ngominhtam1998.github.io/stockclub/`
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

## 90-Second Demo Video Script

- **0:00 – 0:15 | Hook & Live On-Chain SVG Card (Hero)**
  - Open `https://ngominhtam1998.github.io/stockclub/`. Highlight the Non-US Compliance Banner and hover over the live Base Sepolia `StockGiftCardNFT.tokenURI(1)` holographic card on the right.
  - Voiceover: *"Meet StockClub — turning Coinbase's Base B20 tokenized stocks into 100% on-chain dynamic SVG Gift Cards and split-fair Holder Clubs, with zero token launch. This card right here is rendered straight from Base Sepolia Solidity — minted with 10 `$ANTc`, and after a live 2:1 stock split transaction, its on-chain SVG automatically updated to 20.0000 shares at 2.0000x."*
- **0:15 – 0:38 | Interactive Giftable Stock Card Studio**
  - Scroll to **Giftable B20 Stock Card Studio**. Pick `$SPCXc` or `$SNDKc (8.00x)` from the live Base Mainnet feed, slide amount, switch foil editions (`Pioneer`, `Split Survivor`, `Orbit Club`, `Diamond Bull`), type a dedication note, toggle `2:1 Split` / `8:1 Split` and `Redeemed Stub` to show the live SVG update, and click **Download .SVG Collectible** & **Copy Shareable Gift Link**.
  - Voiceover: *"Pick any of Base's 435 live B20 stocks, choose a holographic foil edition, add an on-chain dedication note, and watch corporate splits update the card live. When redeemed, the recipient gets exact underlying equity with 0 wei leak while the card becomes a soulbound commemorative stub."*
- **0:38 – 0:58 | Holder Clubs, Anti-Whale Sqrt Polls & Split-Fairness Simulator**
  - Scroll to **Holder Clubs**, show the 4 live Base Sepolia clubs (`$ANTc AI Pioneers`, `$NVDAc Compute Cartel`, `$SPCXc Orbit Club`, `$SNDKc 8x Split Survivors`). Drag the **Anti-Whale Capped Sqrt Voting** slider to show 30 regular `$100` holders outvoting a `$1,000,000` whale (`30,000 > 25,000`).
  - Scroll to **Split-Fairness Tier Simulator**, click `8:1 Split (SNDKc)`: show StockClub preserving exact `$2,899.20` `Whale` tier while naive stock apps wrongly kick the holder down to `Holder` (`-88%`).
- **0:58 – 1:20 | Live Base Sepolia Proof Explorer & Browser RPC Verification**
  - Scroll to **Live Base Sepolia Proof Explorer**. Click **Re-Fetch Live from `sepolia.base.org`** — show the green banner verifying live Base Sepolia block number, live `tokenURI(1..3)` SVG cards (including Card #3 `REDEEMED - SOULBOUND STUB`), and live `ClubPolicyGate` reverting US address `0x...5555` with selector `0xda7925d6` (`UsJurisdictionBlocked()`).
- **1:20 – 1:30 | Close & Engineering Proof**
  - Click through to `DEPLOYMENTS.md` / Basescan TXs. Voiceover: *"34 Foundry unit, fuzz, and invariant tests passing with 0 warnings, 12 Node engine parity tests, and 34 real confirmed Base Sepolia transactions. StockClub — bringing collectible culture to Base B20 stocks."*
