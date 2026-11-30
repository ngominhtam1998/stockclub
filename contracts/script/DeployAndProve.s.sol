// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ClubPolicyGate} from "../src/ClubPolicyGate.sol";
import {B20ClubEquity} from "../src/B20ClubEquity.sol";
import {StockGiftCardNFT} from "../src/StockGiftCardNFT.sol";
import {ConvictionClubHub} from "../src/ConvictionClubHub.sol";

interface VmScript {
    function startBroadcast() external;
    function stopBroadcast() external;
}

/// @title DeployAndProve
/// @notice Deploys StockClub to Base Sepolia (84532) and runs live on-chain proof transactions:
///         Non-US attestation, permanent US block, 4 Holder Clubs, 3 live on-chain SVG Gift Cards,
///         2:1 corporate split proving tier & card invariance, sqrt conviction voting,
///         perk pass claim, and zero-leak Gift Card #3 redemption into a soulbound stub.
contract DeployAndProve {
    VmScript internal constant vm = VmScript(address(uint160(uint256(keccak256("hevm cheat code")))));

    address public constant US_BLOCKED_TEST_ADDR = address(0x0000000000000000000000000000000000005555);

    function run() external {
        vm.startBroadcast();

        address deployer = msg.sender;

        // 1. Deploy ClubPolicyGate
        ClubPolicyGate gate = new ClubPolicyGate(deployer);

        // 2. Deploy 4 B20ClubEquity tokens mirroring live Base Mainnet B20 multipliers
        B20ClubEquity antc = new B20ClubEquity("Anthropic, PBC (B20 Sepolia)", "ANTc", 1e18, deployer);
        B20ClubEquity nvdac =
            new B20ClubEquity("NVIDIA Corporation (B20 Sepolia)", "NVDAc", 1_000537939576369400, deployer);
        B20ClubEquity spcxc = new B20ClubEquity("SpaceX (B20 Sepolia)", "SPCXc", 1e18, deployer);
        B20ClubEquity sndkc = new B20ClubEquity("Sandisk Corporation (B20 Sepolia)", "SNDKc", 8e18, deployer);

        // 3. Deploy StockGiftCardNFT (100% on-chain dynamic SVG ERC-721)
        StockGiftCardNFT giftCards = new StockGiftCardNFT(address(gate));

        // 4. Deploy ConvictionClubHub (multiplier-fair clubs, perks, capped sqrt votes)
        ConvictionClubHub hub = new ConvictionClubHub(address(gate), address(giftCards), deployer);

        // 5. Attest Non-US member (SG) and permanently block US test address
        gate.attestMember(deployer, "SG");
        gate.flagUsAddress(US_BLOCKED_TEST_ADDR);

        // 6. Register 4 Holder Clubs with live Base Mainnet Chainlink NAV benchmarks
        uint256 antcClub =
            hub.registerClub(address(antc), "$ANTc AI Pioneers", "Frontier AI believers on Base", 96_64000000);
        hub.registerClub(address(nvdac), "$NVDAc Compute Cartel", "GPU supercycle & dividend club", 149_66000000);
        uint256 spcxcClub =
            hub.registerClub(address(spcxc), "$SPCXc Orbit Club", "Starship & Mars mission holders", 132_03000000);
        hub.registerClub(address(sndkc), "$SNDKc 8x Split Survivors", "8:1 split-proof B20 veterans", 91_76000000);

        // 7. Create tier-gated club perks
        hub.createPerk(antcClub, "AI Pioneer Digital Patch", ConvictionClubHub.Tier.Holder);
        hub.createPerk(antcClub, "Anthropic Research Roundtable", ConvictionClubHub.Tier.Whale);
        hub.createPerk(antcClub, "Diamond Founders Summit Pass", ConvictionClubHub.Tier.DiamondHands);
        hub.createPerk(spcxcClub, "Orbit Club Launch Badge", ConvictionClubHub.Tier.Holder);

        // 8. Seed testnet B20 balances & approve Gift Card contract
        antc.mint(deployer, 40e8); // $3,865.60 -> Whale tier
        nvdac.mint(deployer, 20e8); // ~$2,994.81 -> Whale tier
        spcxc.mint(deployer, 25e8); // $3,300.75 -> Whale tier
        sndkc.mint(deployer, 5e8); // 5 raw * 8x = 40 effective shares = $3,670.40 -> Whale tier

        antc.approve(address(giftCards), 10e8);
        spcxc.approve(address(giftCards), 5e8);
        sndkc.approve(address(giftCards), 2_50000000);

        // 9. Mint 3 live On-Chain SVG Stock Gift Cards
        giftCards.mintGiftCard(
            address(antc), deployer, 10e8, StockGiftCardNFT.Edition.Pioneer, "Welcome to Base AI Pioneers!"
        );
        giftCards.mintGiftCard(
            address(spcxc), deployer, 5e8, StockGiftCardNFT.Edition.OrbitClub, "Next stop Mars on Base!"
        );
        uint256 sndkcCardId = giftCards.mintGiftCard(
            address(sndkc), deployer, 2_50000000, StockGiftCardNFT.Edition.SplitSurvivor, "8x Split Survivor Stub!"
        );

        // 10. Apply 2:1 corporate split on ANTc (mult 1e18 -> 2e18, NAV $96.64 -> $48.32)
        //     Gift Card #1 live SVG auto-updates 10.0000 -> 20.0000 shares while member USD & Whale tier stay invariant!
        antc.applyMultiplier(2e18);
        hub.updateClubNav(antcClub, 48_32000000);

        // 11. Cast capped square-root conviction votes & claim tier-gated club perks
        hub.castConvictionVote(antcClub, ConvictionClubHub.Sentiment.Bullish);
        hub.castConvictionVote(spcxcClub, ConvictionClubHub.Sentiment.Bullish);
        hub.claimPerk(antcClub, 0); // Holder perk
        hub.claimPerk(antcClub, 1); // Whale perk (proving 2:1 split preserved Whale tier!)

        // 12. Redeem Gift Card #3 (SNDKc) cleanly -> 0 wei residual, card #3 becomes Soulbound Stub
        giftCards.redeemGiftCard(sndkcCardId);

        vm.stopBroadcast();
    }
}
