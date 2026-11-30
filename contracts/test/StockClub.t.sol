// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ClubPolicyGate} from "../src/ClubPolicyGate.sol";
import {B20ClubEquity} from "../src/B20ClubEquity.sol";
import {StockGiftCardNFT} from "../src/StockGiftCardNFT.sol";
import {ConvictionClubHub} from "../src/ConvictionClubHub.sol";

interface Vm {
    function prank(address) external;
    function startPrank(address) external;
    function stopPrank() external;
    function expectRevert(bytes4) external;
    function expectRevert(bytes calldata) external;
    function assume(bool) external;
}

abstract contract MiniTest {
    Vm internal constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    function assertEq(uint256 a, uint256 b, string memory msg_) internal pure {
        if (a != b) revert(msg_);
    }

    function assertEq(address a, address b, string memory msg_) internal pure {
        if (a != b) revert(msg_);
    }

    function assertEq(bytes2 a, bytes2 b, string memory msg_) internal pure {
        if (a != b) revert(msg_);
    }

    function assertEq(string memory a, string memory b, string memory msg_) internal pure {
        if (keccak256(bytes(a)) != keccak256(bytes(b))) revert(msg_);
    }

    function assertTrue(bool cond, string memory msg_) internal pure {
        if (!cond) revert(msg_);
    }

    function assertFalse(bool cond, string memory msg_) internal pure {
        if (cond) revert(msg_);
    }

    function assertGt(uint256 a, uint256 b, string memory msg_) internal pure {
        if (a <= b) revert(msg_);
    }

    function assertLe(uint256 a, uint256 b, string memory msg_) internal pure {
        if (a > b) revert(msg_);
    }

    function startsWith(string memory haystack, string memory prefix) internal pure returns (bool) {
        bytes memory h = bytes(haystack);
        bytes memory p = bytes(prefix);
        if (p.length > h.length) return false;
        for (uint256 i = 0; i < p.length; i++) {
            if (h[i] != p[i]) return false;
        }
        return true;
    }

    function contains(string memory haystack, string memory needle) internal pure returns (bool) {
        bytes memory h = bytes(haystack);
        bytes memory n = bytes(needle);
        if (n.length == 0 || n.length > h.length) return false;
        for (uint256 i = 0; i <= h.length - n.length; i++) {
            bool ok = true;
            for (uint256 j = 0; j < n.length; j++) {
                if (h[i + j] != n[j]) {
                    ok = false;
                    break;
                }
            }
            if (ok) return true;
        }
        return false;
    }

    function decodeBase64(bytes memory data) internal pure returns (bytes memory) {
        uint256 len = data.length;
        require(len % 4 == 0 && len > 0, "invalid b64 len");
        uint256 padding = 0;
        if (data[len - 1] == "=") padding++;
        if (data[len - 2] == "=") padding++;
        uint256 outLen = (len / 4) * 3 - padding;
        bytes memory out = new bytes(outLen);

        uint256 j = 0;
        for (uint256 i = 0; i < len; i += 4) {
            uint256 a = _b64Val(data[i]);
            uint256 b = _b64Val(data[i + 1]);
            uint256 c = data[i + 2] == "=" ? 0 : _b64Val(data[i + 2]);
            uint256 d = data[i + 3] == "=" ? 0 : _b64Val(data[i + 3]);

            uint256 triple = (a << 18) | (b << 12) | (c << 6) | d;
            if (j < outLen) out[j++] = bytes1(uint8((triple >> 16) & 0xFF));
            if (j < outLen) out[j++] = bytes1(uint8((triple >> 8) & 0xFF));
            if (j < outLen) out[j++] = bytes1(uint8(triple & 0xFF));
        }
        return out;
    }

    function sliceBytes(bytes memory data, uint256 start, uint256 end) internal pure returns (bytes memory) {
        bytes memory res = new bytes(end - start);
        for (uint256 i = start; i < end; i++) {
            res[i - start] = data[i];
        }
        return res;
    }

    function indexOfBytes(bytes memory haystack, bytes memory needle, uint256 fromIdx) internal pure returns (uint256) {
        for (uint256 i = fromIdx; i + needle.length <= haystack.length; i++) {
            bool ok = true;
            for (uint256 j = 0; j < needle.length; j++) {
                if (haystack[i + j] != needle[j]) {
                    ok = false;
                    break;
                }
            }
            if (ok) return i;
        }
        revert("needle not found");
    }

    function _b64Val(bytes1 ch) private pure returns (uint256) {
        uint8 c = uint8(ch);
        if (c >= 65 && c <= 90) return c - 65; // A-Z
        if (c >= 97 && c <= 122) return c - 71; // a-z
        if (c >= 48 && c <= 57) return c + 4; // 0-9
        if (c == 43) return 62; // +
        if (c == 47) return 63; // /
        revert("invalid b64 char");
    }
}

contract StockClubTest is MiniTest {
    ClubPolicyGate internal gate;
    B20ClubEquity internal antc;
    B20ClubEquity internal nvdac;
    B20ClubEquity internal spcxc;
    B20ClubEquity internal sndkc;
    StockGiftCardNFT internal giftCards;
    ConvictionClubHub internal hub;

    address internal alice = address(0xA11CE);
    address internal bob = address(0xB0B);
    address internal carol = address(0xCA201);
    address internal usUser = address(0xDEAD05);
    address internal unattested = address(0xBEEF);

    uint256 internal antcClubId;
    uint256 internal nvdacClubId;
    uint256 internal spcxcClubId;
    uint256 internal sndkcClubId;

    function setUp() public {
        gate = new ClubPolicyGate(address(this));
        antc = new B20ClubEquity("Anthropic, PBC (B20 Testnet)", "ANTc", 1e18, address(this));
        nvdac = new B20ClubEquity("NVIDIA Corporation (B20 Testnet)", "NVDAc", 1_000537939576369400, address(this));
        spcxc = new B20ClubEquity("SpaceX (B20 Testnet)", "SPCXc", 1e18, address(this));
        sndkc = new B20ClubEquity("Sandisk Corporation (B20 Testnet)", "SNDKc", 8e18, address(this));

        giftCards = new StockGiftCardNFT(address(gate));
        hub = new ConvictionClubHub(address(gate), address(giftCards), address(this));

        gate.attestMember(alice, "SG");
        gate.attestMember(bob, "VN");
        gate.attestMember(carol, "JP");
        gate.flagUsAddress(usUser);

        antcClubId = hub.registerClub(address(antc), "$ANTc AI Pioneers", "Anthropic believers on Base", 96_64000000);
        nvdacClubId = hub.registerClub(address(nvdac), "$NVDAc Compute Cartel", "GPU supercycle club", 149_66000000);
        spcxcClubId = hub.registerClub(address(spcxc), "$SPCXc Orbit Club", "Starship believers on Base", 132_03000000);
        sndkcClubId = hub.registerClub(address(sndkc), "$SNDKc 8x Split Survivors", "8x split-proof holders", 91_76000000);

        hub.createPerk(antcClubId, "AI Pioneer Digital Patch", ConvictionClubHub.Tier.Holder);
        hub.createPerk(antcClubId, "Anthropic Research Roundtable", ConvictionClubHub.Tier.Whale);
        hub.createPerk(antcClubId, "Diamond Founders Summit Pass", ConvictionClubHub.Tier.DiamondHands);

        antc.mint(alice, 500e8);
        spcxc.mint(alice, 200e8);
        sndkc.mint(alice, 50e8);
    }

    // -------------------------------------------------------------------------
    // A. ClubPolicyGate & Non-US Compliance (6 tests)
    // -------------------------------------------------------------------------

    function test_PolicyGate_AttestNonUsSucceeds() public {
        address dave = address(0xDA7E);
        gate.attestMember(dave, "GB");
        assertTrue(gate.checkEligible(dave), "dave should be eligible");
        assertEq(gate.jurisdictionOf(dave), bytes2("GB"), "jurisdiction GB");
    }

    function test_PolicyGate_UsAttestationReverts() public {
        address yank = address(0x1155);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        gate.attestMember(yank, "US");
    }

    function test_PolicyGate_FlagUsAddressIsPermanent() public {
        assertTrue(gate.isUsBlocked(usUser), "usUser flagged");
        assertFalse(gate.checkEligible(usUser), "usUser not eligible");
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        gate.attestMember(usUser, "SG");
    }

    function test_PolicyGate_UnattestedAccountRevertsUsJurisdictionBlocked() public {
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        gate.requireEligible(unattested);
    }

    function test_PolicyGate_NonOwnerCannotAttestOrFlag() public {
        vm.prank(alice);
        vm.expectRevert(ClubPolicyGate.Unauthorized.selector);
        gate.attestMember(unattested, "KR");

        vm.prank(alice);
        vm.expectRevert(ClubPolicyGate.Unauthorized.selector);
        gate.flagUsAddress(bob);
    }

    function test_PolicyGate_RevokeNonUsBlocksAccess() public {
        gate.revokeMember(carol);
        assertFalse(gate.checkEligible(carol), "revoked carol ineligible");
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        gate.requireEligible(carol);
    }

    // -------------------------------------------------------------------------
    // B. B20ClubEquity Multiplier Mechanics (4 tests)
    // -------------------------------------------------------------------------

    function test_B20Equity_DecimalsAndInitialMultiplier() public view {
        assertEq(uint256(antc.decimals()), 8, "decimals=8");
        assertEq(antc.multiplier(), 1e18, "antc mult=1e18");
        assertEq(sndkc.multiplier(), 8e18, "sndkc mult=8e18");
        assertEq(sndkc.effectiveBalanceOf(alice), 400e8, "50 raw * 8x = 400 effective");
    }

    function test_B20Equity_ApplyMultiplierScalesEffectiveBalance() public {
        antc.applyMultiplier(2e18);
        assertEq(antc.balanceOf(alice), 500e8, "raw stays 500");
        assertEq(antc.effectiveBalanceOf(alice), 1000e8, "effective doubles to 1000");
    }

    function test_B20Equity_ZeroMultiplierReverts() public {
        vm.expectRevert(B20ClubEquity.InvalidMultiplier.selector);
        antc.applyMultiplier(0);
    }

    function test_B20Equity_TransferAndAllowance() public {
        vm.prank(alice);
        antc.approve(bob, 25e8);
        vm.prank(bob);
        bool ok = antc.transferFrom(alice, carol, 25e8);
        assertTrue(ok, "transferFrom ok");
        assertEq(antc.balanceOf(carol), 25e8, "carol received 25");
        assertEq(antc.allowance(alice, bob), 0, "allowance spent");
    }

    // -------------------------------------------------------------------------
    // C. StockGiftCardNFT On-Chain SVG, Backing & Soulbound Stub (11 tests)
    // -------------------------------------------------------------------------

    function _mintGift(address from, address to, B20ClubEquity eq, uint256 rawAmt, StockGiftCardNFT.Edition ed, string memory note)
        internal
        returns (uint256 id)
    {
        vm.startPrank(from);
        eq.approve(address(giftCards), rawAmt);
        id = giftCards.mintGiftCard(address(eq), to, rawAmt, ed, note);
        vm.stopPrank();
    }

    function test_GiftCard_MintLocksExactCollateralAndMintsERC721() public {
        uint256 id = _mintGift(alice, bob, antc, 10e8, StockGiftCardNFT.Edition.Pioneer, "Welcome to AI Pioneers!");
        assertEq(id, 1, "first id=1");
        assertEq(giftCards.ownerOf(id), bob, "bob owns card");
        assertEq(giftCards.balanceOf(bob), 1, "bob nft balance=1");
        assertEq(antc.balanceOf(address(giftCards)), 10e8, "contract holds 10 ANTc");
        assertEq(giftCards.totalLockedByEquity(address(antc)), 10e8, "locked tracked");
        assertEq(giftCards.lockedRawOfHolder(address(antc), bob), 10e8, "holder locked tracked");
    }

    function test_GiftCard_TokenUriEmitsValidBase64JsonAndSvg() public {
        uint256 id = _mintGift(alice, bob, antc, 10e8, StockGiftCardNFT.Edition.Pioneer, "Happy Base Day!");
        string memory uri = giftCards.tokenURI(id);
        assertTrue(startsWith(uri, "data:application/json;base64,"), "valid data json uri");

        bytes memory uriBytes = bytes(uri);
        bytes memory jsonB64 = sliceBytes(uriBytes, 29, uriBytes.length);
        bytes memory jsonBytes = decodeBase64(jsonB64);
        string memory jsonStr = string(jsonBytes);

        assertTrue(contains(jsonStr, '"name":"StockClub Gift #1 ($ANTc)"'), "json name");
        assertTrue(contains(jsonStr, '"image":"data:image/svg+xml;base64,'), "json svg data uri");
        assertTrue(contains(jsonStr, '"value":"PIONEER"'), "json edition");
        assertTrue(contains(jsonStr, '"value":"10.0000"'), "json effective shares");

        // Extract and decode inner Base64 SVG
        bytes memory marker = bytes("data:image/svg+xml;base64,");
        uint256 start = indexOfBytes(jsonBytes, marker, 0) + marker.length;
        uint256 end = indexOfBytes(jsonBytes, bytes('"'), start);
        string memory svgStr = string(decodeBase64(sliceBytes(jsonBytes, start, end)));

        assertTrue(startsWith(svgStr, "<svg "), "svg open tag");
        assertTrue(contains(svgStr, "</svg>"), "svg close tag");
        assertTrue(contains(svgStr, "$ANTc"), "svg ticker");
        assertTrue(contains(svgStr, "10.0000 shares"), "svg shares");
        assertTrue(contains(svgStr, "1.0000x"), "svg mult");
        assertTrue(contains(svgStr, "Happy Base Day!"), "svg note");
        assertTrue(contains(svgStr, "ACTIVE GIFT - REDEEMABLE"), "svg active status");
    }

    function test_GiftCard_SvgLiveUpdatesOnCorporateSplitMultiplier() public {
        uint256 id = _mintGift(alice, bob, antc, 10e8, StockGiftCardNFT.Edition.SplitSurvivor, "Split proof!");
        assertEq(giftCards.liveEffectiveShares(id), 10e8, "pre-split 10");
        assertTrue(contains(giftCards.renderSvg(id), "10.0000 shares"), "svg 10 shares");

        // 2:1 corporate split
        antc.applyMultiplier(2e18);
        assertEq(giftCards.liveEffectiveShares(id), 20e8, "post 2:1 split 20");
        string memory svg2x = giftCards.renderSvg(id);
        assertTrue(contains(svg2x, "20.0000 shares"), "svg updated to 20 shares");
        assertTrue(contains(svg2x, "2.0000x"), "svg updated to 2.0000x");

        // 8:1 corporate split
        antc.applyMultiplier(8e18);
        assertEq(giftCards.liveEffectiveShares(id), 80e8, "post 8:1 split 80");
        string memory svg8x = giftCards.renderSvg(id);
        assertTrue(contains(svg8x, "80.0000 shares"), "svg updated to 80 shares");
        assertTrue(contains(svg8x, "8.0000x"), "svg updated to 8.0000x");
    }

    function test_GiftCard_RedeemReturnsExactCollateralAndBecomesSoulboundStub() public {
        uint256 id = _mintGift(alice, bob, antc, 15e8, StockGiftCardNFT.Edition.OrbitClub, "To the moon!");
        antc.applyMultiplier(2e18);

        vm.prank(bob);
        uint256 rawOut = giftCards.redeemGiftCard(id);

        assertEq(rawOut, 15e8, "exact 15 raw returned");
        assertEq(antc.balanceOf(bob), 15e8, "bob wallet holds 15 raw");
        assertEq(antc.effectiveBalanceOf(bob), 30e8, "bob effective balance = 30 shares post 2:1");
        assertEq(antc.balanceOf(address(giftCards)), 0, "0 wei leak in vault");
        assertEq(giftCards.totalLockedByEquity(address(antc)), 0, "0 locked");
        assertEq(giftCards.ownerOf(id), bob, "bob keeps commemorative soulbound stub");
        assertTrue(contains(giftCards.renderSvg(id), "REDEEMED - SOULBOUND STUB"), "svg updated to stub");
    }

    function test_GiftCard_DoubleRedeemReverts() public {
        uint256 id = _mintGift(alice, bob, antc, 5e8, StockGiftCardNFT.Edition.DiamondBull, "Once only");
        vm.startPrank(bob);
        giftCards.redeemGiftCard(id);
        vm.expectRevert(StockGiftCardNFT.AlreadyRedeemed.selector);
        giftCards.redeemGiftCard(id);
        vm.stopPrank();
    }

    function test_GiftCard_RedeemedStubTransferRevertsSoulbound() public {
        uint256 id = _mintGift(alice, bob, antc, 5e8, StockGiftCardNFT.Edition.Pioneer, "Soulbound after claim");
        vm.startPrank(bob);
        giftCards.redeemGiftCard(id);
        vm.expectRevert(StockGiftCardNFT.SoulboundRedeemedStub.selector);
        giftCards.transferFrom(bob, carol, id);
        vm.stopPrank();
    }

    function test_GiftCard_ActiveGiftTransferUpdatesLockedHolderTracking() public {
        uint256 id = _mintGift(alice, bob, antc, 12e8, StockGiftCardNFT.Edition.OrbitClub, "Pass it on");
        assertEq(giftCards.lockedRawOfHolder(address(antc), bob), 12e8, "bob locked 12");
        assertEq(giftCards.lockedRawOfHolder(address(antc), carol), 0, "carol locked 0");

        vm.prank(bob);
        giftCards.transferFrom(bob, carol, id);

        assertEq(giftCards.ownerOf(id), carol, "carol now owns");
        assertEq(giftCards.lockedRawOfHolder(address(antc), bob), 0, "bob locked 0");
        assertEq(giftCards.lockedRawOfHolder(address(antc), carol), 12e8, "carol locked 12");
    }

    function test_GiftCard_BlocksUsAndUnattestedSenderRecipientTransfer() public {
        antc.mint(usUser, 10e8);
        antc.mint(unattested, 10e8);

        // US sender blocked
        vm.startPrank(usUser);
        antc.approve(address(giftCards), 10e8);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        giftCards.mintGiftCard(address(antc), bob, 1e8, StockGiftCardNFT.Edition.Pioneer, "nope");
        vm.stopPrank();

        // Unattested sender blocked
        vm.startPrank(unattested);
        antc.approve(address(giftCards), 10e8);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        giftCards.mintGiftCard(address(antc), bob, 1e8, StockGiftCardNFT.Edition.Pioneer, "nope");
        vm.stopPrank();

        // US recipient blocked
        vm.startPrank(alice);
        antc.approve(address(giftCards), 10e8);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        giftCards.mintGiftCard(address(antc), usUser, 1e8, StockGiftCardNFT.Edition.Pioneer, "nope");
        vm.stopPrank();

        // Transfer of active gift to US user blocked
        uint256 id = _mintGift(alice, bob, antc, 2e8, StockGiftCardNFT.Edition.Pioneer, "valid");
        vm.prank(bob);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        giftCards.transferFrom(bob, usUser, id);
    }

    function test_GiftCard_RejectsXmlJsonInjectionInDedication() public {
        vm.startPrank(alice);
        antc.approve(address(giftCards), 10e8);

        vm.expectRevert(StockGiftCardNFT.InvalidDedication.selector);
        giftCards.mintGiftCard(address(antc), bob, 1e8, StockGiftCardNFT.Edition.Pioneer, "<script>alert(1)</script>");

        vm.expectRevert(StockGiftCardNFT.InvalidDedication.selector);
        giftCards.mintGiftCard(address(antc), bob, 1e8, StockGiftCardNFT.Edition.Pioneer, 'quote"break');

        vm.expectRevert(StockGiftCardNFT.InvalidDedication.selector);
        giftCards.mintGiftCard(
            address(antc),
            bob,
            1e8,
            StockGiftCardNFT.Edition.Pioneer,
            "this dedication string is deliberately way longer than sixty-four bytes!"
        );
        vm.stopPrank();
    }

    function test_GiftCard_AllFourEditionsRenderDistinctPalettes() public {
        uint256 id0 = _mintGift(alice, bob, antc, 1e8, StockGiftCardNFT.Edition.Pioneer, "e0");
        uint256 id1 = _mintGift(alice, bob, antc, 1e8, StockGiftCardNFT.Edition.SplitSurvivor, "e1");
        uint256 id2 = _mintGift(alice, bob, antc, 1e8, StockGiftCardNFT.Edition.OrbitClub, "e2");
        uint256 id3 = _mintGift(alice, bob, antc, 1e8, StockGiftCardNFT.Edition.DiamondBull, "e3");

        assertTrue(contains(giftCards.renderSvg(id0), "PIONEER"), "ed 0");
        assertTrue(contains(giftCards.renderSvg(id1), "SPLIT SURVIVOR"), "ed 1");
        assertTrue(contains(giftCards.renderSvg(id2), "ORBIT CLUB"), "ed 2");
        assertTrue(contains(giftCards.renderSvg(id3), "DIAMOND BULL"), "ed 3");
    }

    function test_GiftCard_NonOwnerCannotRedeem() public {
        uint256 id = _mintGift(alice, bob, antc, 5e8, StockGiftCardNFT.Edition.Pioneer, "for bob");
        vm.prank(alice);
        vm.expectRevert(StockGiftCardNFT.NotAuthorized.selector);
        giftCards.redeemGiftCard(id);
    }

    // -------------------------------------------------------------------------
    // D. ConvictionClubHub Tiers, Splits, Perks, Sqrt Voting & Leaderboard (9 tests)
    // -------------------------------------------------------------------------

    function test_ClubHub_TierBoundariesExact() public view {
        assertEq(uint256(hub.tierForEconomicUsd8(0)), uint256(ConvictionClubHub.Tier.Observer), "$0 Observer");
        assertEq(uint256(hub.tierForEconomicUsd8(99_99999999)), uint256(ConvictionClubHub.Tier.Observer), "$99.99 Observer");
        assertEq(uint256(hub.tierForEconomicUsd8(100_00000000)), uint256(ConvictionClubHub.Tier.Holder), "$100 Holder");
        assertEq(uint256(hub.tierForEconomicUsd8(2499_99999999)), uint256(ConvictionClubHub.Tier.Holder), "$2499.99 Holder");
        assertEq(uint256(hub.tierForEconomicUsd8(2500_00000000)), uint256(ConvictionClubHub.Tier.Whale), "$2500 Whale");
        assertEq(uint256(hub.tierForEconomicUsd8(10000_00000000)), uint256(ConvictionClubHub.Tier.DiamondHands), "$10k Diamond");
    }

    function test_ClubHub_Split2xAnd8xPreserveExactEconomicUsdAndTier() public {
        // Bob holds 30 ANTc at $96.64/share = $2,899.20 -> Whale tier
        antc.mint(bob, 30e8);
        uint256 usdBefore = hub.memberEconomicUsd8(antcClubId, bob);
        ConvictionClubHub.Tier tierBefore = hub.memberTier(antcClubId, bob);
        assertEq(usdBefore, 2899_20000000, "$2899.20 before split");
        assertEq(uint256(tierBefore), uint256(ConvictionClubHub.Tier.Whale), "Whale before split");

        // 2:1 split: multiplier 1e18 -> 2e18, per-share NAV $96.64 -> $48.32
        antc.applyMultiplier(2e18);
        hub.updateClubNav(antcClubId, 48_32000000);
        assertEq(hub.memberEconomicUsd8(antcClubId, bob), usdBefore, "USD invariant on 2:1 split");
        assertEq(uint256(hub.memberTier(antcClubId, bob)), uint256(tierBefore), "Tier invariant on 2:1 split");

        // 8:1 split from original: multiplier -> 8e18, per-share NAV $96.64 / 8 = $12.08
        antc.applyMultiplier(8e18);
        hub.updateClubNav(antcClubId, 12_08000000);
        assertEq(hub.memberEconomicUsd8(antcClubId, bob), usdBefore, "USD invariant on 8:1 split");
        assertEq(uint256(hub.memberTier(antcClubId, bob)), uint256(tierBefore), "Tier invariant on 8:1 split");
    }

    function test_ClubHub_DividendMultiplierGrowsEconomicValue() public {
        // SANc-style +1.0571% reinvested dividend multiplier increase
        antc.mint(bob, 100e8);
        uint256 usdBefore = hub.memberEconomicUsd8(antcClubId, bob);
        antc.applyMultiplier(1_010571080000000000);
        uint256 usdAfter = hub.memberEconomicUsd8(antcClubId, bob);
        assertGt(usdAfter, usdBefore, "dividend accrual increases economic value");
    }

    function test_ClubHub_UnredeemedGiftCardCountsTowardConvictionSeamlessOnRedeem() public {
        // Gift 30 ANTc (~$2,899.20) to Bob -> Bob immediately qualifies as Whale while holding NFT
        uint256 id = _mintGift(alice, bob, antc, 30e8, StockGiftCardNFT.Edition.DiamondBull, "Whale gift");
        uint256 usdLocked = hub.memberEconomicUsd8(antcClubId, bob);
        assertEq(uint256(hub.memberTier(antcClubId, bob)), uint256(ConvictionClubHub.Tier.Whale), "Whale via NFT");

        // Bob redeems gift card -> 0 wei gap in economic value or tier
        vm.prank(bob);
        giftCards.redeemGiftCard(id);
        assertEq(hub.memberEconomicUsd8(antcClubId, bob), usdLocked, "exact continuity after redeem");
        assertEq(uint256(hub.memberTier(antcClubId, bob)), uint256(ConvictionClubHub.Tier.Whale), "still Whale");
    }

    function test_ClubHub_PerkClaimRequiresTierAndBlocksDoubleClaim() public {
        // Carol has 0 ANTc (Observer) -> cannot claim Holder perk #0
        vm.prank(carol);
        vm.expectRevert(
            abi.encodeWithSelector(
                ConvictionClubHub.InsufficientTier.selector,
                ConvictionClubHub.Tier.Observer,
                ConvictionClubHub.Tier.Holder
            )
        );
        hub.claimPerk(antcClubId, 0);

        // Give Carol 2 ANTc ($193.28 -> Holder)
        antc.mint(carol, 2e8);
        vm.prank(carol);
        hub.claimPerk(antcClubId, 0);
        assertTrue(hub.hasClaimedPerk(antcClubId, 0, carol), "perk claimed");

        // Second claim reverts
        vm.prank(carol);
        vm.expectRevert(ConvictionClubHub.AlreadyClaimedPerk.selector);
        hub.claimPerk(antcClubId, 0);

        // Whale perk #1 still gated
        vm.prank(carol);
        vm.expectRevert(
            abi.encodeWithSelector(
                ConvictionClubHub.InsufficientTier.selector,
                ConvictionClubHub.Tier.Holder,
                ConvictionClubHub.Tier.Whale
            )
        );
        hub.claimPerk(antcClubId, 1);
    }

    function test_ClubHub_SqrtVotingPreventsWhaleCapture() public {
        // 1 mega-whale with $1,000,000 in ANTc votes Bearish -> capped at 25,000 power
        address megaWhale = address(0x9999);
        gate.attestMember(megaWhale, "CH");
        antc.mint(megaWhale, 11_000e8); // > $1,063,040
        vm.prank(megaWhale);
        hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Bearish);

        // 30 regular community holders with ~$106 each (1.1 ANTc = $106.30 -> power = sqrt(106*10000) = 1029)
        for (uint160 i = 1; i <= 30; i++) {
            address voter = address(0x5000 + i);
            gate.attestMember(voter, "VN");
            antc.mint(voter, 110_000_000); // 1.1 ANTc
            vm.prank(voter);
            hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Bullish);
        }

        (, , , , , , uint256 bull, , uint256 bear, ) = hub.clubs(antcClubId);
        assertEq(bear, hub.MAX_VOTE_POWER(), "whale capped at 25,000");
        assertGt(bull, bear, "30 small community holders outvote $1M whale!");
    }

    function test_ClubHub_VoteUpdateDoesNotInflateTotals() public {
        antc.mint(bob, 10e8); // $966.40 -> wholeUsd = 966 -> sqrt(9660000) = 3108
        vm.startPrank(bob);
        hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Bullish);
        (, , , , , , uint256 b1, uint256 n1, uint256 r1, ) = hub.clubs(antcClubId);
        assertEq(b1, 3108, "bull=3108");
        assertEq(n1, 0, "neutral=0");
        assertEq(r1, 0, "bear=0");

        // Switch vote to Neutral
        hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Neutral);
        (, , , , , , uint256 b2, uint256 n2, uint256 r2, ) = hub.clubs(antcClubId);
        assertEq(b2, 0, "bull cleared");
        assertEq(n2, 3108, "neutral=3108");
        assertEq(r2, 0, "bear=0");
        vm.stopPrank();
    }

    function test_ClubHub_UsAndUnattestedBlockedFromJoinPerkVote() public {
        antc.mint(usUser, 100e8);

        vm.prank(usUser);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        hub.joinClub(antcClubId);

        vm.prank(usUser);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        hub.claimPerk(antcClubId, 0);

        vm.prank(usUser);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Bullish);

        vm.prank(unattested);
        vm.expectRevert(ClubPolicyGate.UsJurisdictionBlocked.selector);
        hub.joinClub(antcClubId);
    }

    function test_ClubHub_LeaderboardReturnsAccurateTvlGiftsAndSentiment() public {
        _mintGift(alice, bob, antc, 10e8, StockGiftCardNFT.Edition.Pioneer, "ANTc gift");
        _mintGift(alice, carol, sndkc, 5e8, StockGiftCardNFT.Edition.SplitSurvivor, "SNDKc 8x gift");

        vm.prank(bob);
        hub.castConvictionVote(antcClubId, ConvictionClubHub.Sentiment.Bullish);
        vm.prank(bob);
        hub.claimPerk(antcClubId, 0);

        ConvictionClubHub.ClubLeaderboardRow[] memory rows = hub.getClubLeaderboard();
        assertEq(rows.length, 4, "4 clubs");
        assertEq(rows[0].symbol, "ANTc", "club 1 ANTc");
        assertEq(rows[0].giftCardsMinted, 1, "1 ANTc gift");
        assertEq(rows[0].lockedGiftUsd8, 966_40000000, "$966.40 locked in ANTc gift");
        assertEq(rows[0].perksClaimed, 1, "1 perk claimed");
        assertGt(rows[0].bullishPower, 0, "bullish power > 0");

        assertEq(rows[3].symbol, "SNDKc", "club 4 SNDKc");
        assertEq(rows[3].multiplier18, 8e18, "SNDKc 8x");
        // 5 raw SNDKc * 8x = 40 effective shares * $91.76 = $3,670.40
        assertEq(rows[3].lockedGiftUsd8, 3670_40000000, "$3670.40 locked in SNDKc gift");
    }

    // -------------------------------------------------------------------------
    // E. Fuzz Tests (256+ runs each)
    // -------------------------------------------------------------------------

    function testFuzz_GiftCard_MintRedeemZeroWeiLeakAcrossMultipliers(uint96 rawSeed, uint32 multSeed) public {
        uint256 rawAmount = (uint256(rawSeed) % 100_000e8) + 1;
        uint256 newMult = (uint256(multSeed) % 16e18) + 1e17; // 0.1x to 16.1x

        antc.mint(alice, rawAmount);
        uint256 vaultBefore = antc.balanceOf(address(giftCards));
        uint256 bobBefore = antc.balanceOf(bob);

        uint256 id = _mintGift(alice, bob, antc, rawAmount, StockGiftCardNFT.Edition.SplitSurvivor, "Fuzz gift");
        antc.applyMultiplier(newMult);

        uint256 expectedEff = (rawAmount * newMult) / 1e18;
        assertEq(giftCards.liveEffectiveShares(id), expectedEff, "fuzz effective matches");

        vm.prank(bob);
        uint256 redeemed = giftCards.redeemGiftCard(id);

        assertEq(redeemed, rawAmount, "fuzz redeemed raw exact");
        assertEq(antc.balanceOf(bob) - bobBefore, rawAmount, "fuzz bob exact credit");
        assertEq(antc.balanceOf(address(giftCards)), vaultBefore, "fuzz 0 wei leak");
    }

    function testFuzz_SplitInvariance_2xAnd8xNeverChangeTierOrUsd(uint64 rawSeed, uint32 navCentsSeed, bool eightX) public {
        uint256 rawUnits = ((uint256(rawSeed) % 500_000) + 1) * 1e6; // 0.01 to 5000.01 shares
        uint256 navUsd8 = ((uint256(navCentsSeed) % 200_000) + 100) * 1e6; // $1.00 to $2001.00 (exact divisible by 8!)
        uint256 factor = eightX ? 8 : 2;

        B20ClubEquity eq = new B20ClubEquity("Fuzz Equity", "FUZc", 1e18, address(this));
        uint256 cid = hub.registerClub(address(eq), "$FUZc Club", "Fuzz split test", navUsd8);
        eq.mint(carol, rawUnits);

        uint256 usdBefore = hub.memberEconomicUsd8(cid, carol);
        ConvictionClubHub.Tier tierBefore = hub.memberTier(cid, carol);

        // Apply k:1 stock split: multiplier *= factor, per-share NAV /= factor
        eq.applyMultiplier(1e18 * factor);
        hub.updateClubNav(cid, navUsd8 / factor);

        uint256 usdAfter = hub.memberEconomicUsd8(cid, carol);
        ConvictionClubHub.Tier tierAfter = hub.memberTier(cid, carol);

        assertEq(usdAfter, usdBefore, "fuzz split USD invariant");
        assertEq(uint256(tierAfter), uint256(tierBefore), "fuzz split tier invariant");
    }

    function testFuzz_SqrtVotePower_MonotonicAndCapped(uint64 usdA, uint64 usdB) public view {
        uint256 a = uint256(usdA) % 5_000_000;
        uint256 b = uint256(usdB) % 5_000_000;
        if (a > b) (a, b) = (b, a);

        uint256 pA = hub.computeVotePower(a * 1e8);
        uint256 pB = hub.computeVotePower(b * 1e8);

        assertLe(pA, pB, "vote power monotonic");
        assertLe(pB, hub.MAX_VOTE_POWER(), "vote power capped");
    }
}

/// @notice Stateful fuzz handler for StockClub invariants (64 runs x 25 depth).
contract StockClubHandler is MiniTest {
    ClubPolicyGate public gate;
    B20ClubEquity public antc;
    StockGiftCardNFT public giftCards;

    address[3] public actors = [address(0xA11CE), address(0xB0B), address(0xCA201)];
    address public usBlocked = address(0xDEAD05);
    uint256[] public activeCardIds;

    constructor(ClubPolicyGate gate_, StockGiftCardNFT giftCards_) {
        gate = gate_;
        giftCards = giftCards_;
        antc = new B20ClubEquity("Anthropic B20", "ANTc", 1e18, address(this));
        antc.mint(actors[0], 10_000e8);
        antc.mint(actors[1], 10_000e8);
        antc.mint(actors[2], 10_000e8);
    }

    function actMintGift(uint8 senderIdx, uint8 recipIdx, uint64 amountSeed, uint8 edSeed) external {
        address sender = actors[senderIdx % 3];
        address recip = actors[recipIdx % 3];
        uint256 bal = antc.balanceOf(sender);
        if (bal == 0) return;
        uint256 amt = (uint256(amountSeed) % bal) + 1;

        vm.startPrank(sender);
        antc.approve(address(giftCards), amt);
        uint256 id = giftCards.mintGiftCard(
            address(antc), recip, amt, StockGiftCardNFT.Edition(edSeed % 4), "Invariant gift"
        );
        vm.stopPrank();
        activeCardIds.push(id);
    }

    function actTransferGift(uint256 cardSeed, uint8 toIdx) external {
        if (activeCardIds.length == 0) return;
        uint256 id = activeCardIds[cardSeed % activeCardIds.length];
        if (giftCards.getGiftCard(id).redeemed) return;
        address from = giftCards.ownerOf(id);
        address to = actors[toIdx % 3];
        vm.prank(from);
        giftCards.transferFrom(from, to, id);
    }

    function actRedeemGift(uint256 cardSeed) external {
        if (activeCardIds.length == 0) return;
        uint256 id = activeCardIds[cardSeed % activeCardIds.length];
        if (giftCards.getGiftCard(id).redeemed) return;
        address owner = giftCards.ownerOf(id);
        vm.prank(owner);
        giftCards.redeemGiftCard(id);
    }

    function actApplyMultiplier(uint32 multSeed) external {
        uint256 newMult = (uint256(multSeed) % 10e18) + 5e17;
        antc.applyMultiplier(newMult);
    }

    function sumActorLocked() external view returns (uint256 total) {
        for (uint256 i = 0; i < actors.length; i++) {
            total += giftCards.lockedRawOfHolder(address(antc), actors[i]);
        }
    }
}

contract StockClubInvariantTest is MiniTest {
    ClubPolicyGate internal gate;
    B20ClubEquity internal antc;
    StockGiftCardNFT internal giftCards;
    StockClubHandler internal handler;

    address internal constant US_ADDR = address(0xDEAD05);

    function setUp() public {
        gate = new ClubPolicyGate(address(this));
        giftCards = new StockGiftCardNFT(address(gate));
        handler = new StockClubHandler(gate, giftCards);
        antc = handler.antc();

        gate.attestMember(address(0xA11CE), "SG");
        gate.attestMember(address(0xB0B), "VN");
        gate.attestMember(address(0xCA201), "JP");
        gate.flagUsAddress(US_ADDR);
    }

    function targetContracts() public view returns (address[] memory targets) {
        targets = new address[](1);
        targets[0] = address(handler);
    }

    function invariant_GiftCardCollateralExactConservation() public view {
        uint256 contractBal = antc.balanceOf(address(giftCards));
        uint256 trackedLocked = giftCards.totalLockedByEquity(address(antc));
        assertEq(contractBal, trackedLocked, "exact vault collateral conservation");
        assertEq(handler.sumActorLocked(), trackedLocked, "sum of holder locked == totalLocked");
    }

    function invariant_UsAddressNeverBecomesEligible() public view {
        assertTrue(gate.isUsBlocked(US_ADDR), "US flag permanent");
        assertFalse(gate.checkEligible(US_ADDR), "US never eligible");
    }
}
