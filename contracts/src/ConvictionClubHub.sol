// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ClubPolicyGate} from "./ClubPolicyGate.sol";
import {StockGiftCardNFT} from "./StockGiftCardNFT.sol";

interface IB20EquityRead {
    function symbol() external view returns (string memory);
    function multiplier() external view returns (uint256);
    function balanceOf(address account) external view returns (uint256);
    function effectiveTotalSupply() external view returns (uint256);
}

/// @title ConvictionClubHub
/// @notice Multiplier-fair B20 Stock Holder Clubs, tier-gated Perk Passes,
///         capped square-root Community Conviction Votes, and Club Leaderboard.
contract ConvictionClubHub {
    enum Tier {
        Observer,
        Holder,
        Whale,
        DiamondHands
    }

    enum Sentiment {
        None,
        Bullish,
        Neutral,
        Bearish
    }

    struct Club {
        address equity;
        string name;
        string tagline;
        uint256 navUsd8; // Per-economic-share USD NAV (8 decimals)
        uint256 memberCount;
        uint256 perksClaimed;
        uint256 bullishPower;
        uint256 neutralPower;
        uint256 bearishPower;
        bool exists;
    }

    struct Perk {
        string title;
        Tier minTier;
        uint256 claimedCount;
        bool exists;
    }

    struct VoteRecord {
        Sentiment sentiment;
        uint256 power;
    }

    struct ClubLeaderboardRow {
        uint256 clubId;
        address equity;
        string name;
        string symbol;
        uint256 navUsd8;
        uint256 multiplier18;
        uint256 effectiveMarketTvlUsd8;
        uint256 lockedGiftUsd8;
        uint256 giftCardsMinted;
        uint256 memberCount;
        uint256 perksClaimed;
        uint256 bullishPower;
        uint256 neutralPower;
        uint256 bearishPower;
    }

    uint256 public constant MULTIPLIER_SCALE = 1e18;
    uint256 public constant USD_SCALE = 1e8;

    // Multiplier-normalized economic USD tier thresholds (8 decimals)
    uint256 public constant HOLDER_MIN_USD8 = 100 * USD_SCALE; // $100
    uint256 public constant WHALE_MIN_USD8 = 2_500 * USD_SCALE; // $2,500
    uint256 public constant DIAMOND_MIN_USD8 = 10_000 * USD_SCALE; // $10,000

    // Capped square-root conviction power: sqrt(wholeUsd * 1e4), capped at 25,000 ($62,500)
    uint256 public constant MAX_VOTE_POWER = 25_000;

    ClubPolicyGate public immutable policyGate;
    StockGiftCardNFT public immutable giftCards;
    address public owner;

    uint256 public clubCount;
    mapping(uint256 => Club) public clubs;
    mapping(address => uint256) public clubIdByEquity;

    mapping(uint256 => mapping(address => bool)) public isMember;
    mapping(uint256 => uint256) public perkCount;
    mapping(uint256 => mapping(uint256 => Perk)) public perks;
    mapping(uint256 => mapping(uint256 => mapping(address => bool))) public hasClaimedPerk;
    mapping(uint256 => mapping(address => VoteRecord)) public votes;

    error Unauthorized();
    error ZeroAddress();
    error InvalidNav();
    error ClubAlreadyExists();
    error ClubNotFound();
    error PerkNotFound();
    error AlreadyClaimedPerk();
    error InsufficientTier(Tier actual, Tier required);
    error InvalidSentiment();
    error ZeroConvictionPower();

    event ClubCreated(uint256 indexed clubId, address indexed equity, string name, uint256 navUsd8);
    event ClubNavUpdated(uint256 indexed clubId, uint256 oldNavUsd8, uint256 newNavUsd8);
    event MemberJoined(uint256 indexed clubId, address indexed member, Tier tier);
    event PerkCreated(uint256 indexed clubId, uint256 indexed perkId, string title, Tier minTier);
    event PerkClaimed(uint256 indexed clubId, uint256 indexed perkId, address indexed member, Tier tier);
    event ConvictionVoted(
        uint256 indexed clubId, address indexed voter, Sentiment sentiment, uint256 power, uint256 economicUsd8
    );

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    constructor(address policyGate_, address giftCards_, address initialOwner) {
        if (policyGate_ == address(0) || giftCards_ == address(0) || initialOwner == address(0)) {
            revert ZeroAddress();
        }
        policyGate = ClubPolicyGate(policyGate_);
        giftCards = StockGiftCardNFT(giftCards_);
        owner = initialOwner;
    }

    function registerClub(address equity, string calldata clubName, string calldata tagline, uint256 navUsd8)
        external
        onlyOwner
        returns (uint256 clubId)
    {
        if (equity == address(0)) revert ZeroAddress();
        if (navUsd8 == 0) revert InvalidNav();
        if (clubIdByEquity[equity] != 0) revert ClubAlreadyExists();

        clubId = ++clubCount;
        clubIdByEquity[equity] = clubId;
        clubs[clubId] = Club({
            equity: equity,
            name: clubName,
            tagline: tagline,
            navUsd8: navUsd8,
            memberCount: 0,
            perksClaimed: 0,
            bullishPower: 0,
            neutralPower: 0,
            bearishPower: 0,
            exists: true
        });

        emit ClubCreated(clubId, equity, clubName, navUsd8);
    }

    function updateClubNav(uint256 clubId, uint256 newNavUsd8) external onlyOwner {
        Club storage c = clubs[clubId];
        if (!c.exists) revert ClubNotFound();
        if (newNavUsd8 == 0) revert InvalidNav();
        uint256 old = c.navUsd8;
        c.navUsd8 = newNavUsd8;
        emit ClubNavUpdated(clubId, old, newNavUsd8);
    }

    function createPerk(uint256 clubId, string calldata title, Tier minTier)
        external
        onlyOwner
        returns (uint256 perkId)
    {
        if (!clubs[clubId].exists) revert ClubNotFound();
        perkId = perkCount[clubId]++;
        perks[clubId][perkId] = Perk({title: title, minTier: minTier, claimedCount: 0, exists: true});
        emit PerkCreated(clubId, perkId, title, minTier);
    }

    function joinClub(uint256 clubId) external {
        Club storage c = clubs[clubId];
        if (!c.exists) revert ClubNotFound();
        policyGate.requireEligible(msg.sender);

        if (!isMember[clubId][msg.sender]) {
            isMember[clubId][msg.sender] = true;
            c.memberCount += 1;
        }
        emit MemberJoined(clubId, msg.sender, memberTier(clubId, msg.sender));
    }

    /// @notice Claims a tier-gated commemorative perk badge (1 claim per member per perk).
    function claimPerk(uint256 clubId, uint256 perkId) external {
        Club storage c = clubs[clubId];
        if (!c.exists) revert ClubNotFound();
        policyGate.requireEligible(msg.sender);

        Perk storage p = perks[clubId][perkId];
        if (!p.exists) revert PerkNotFound();
        if (hasClaimedPerk[clubId][perkId][msg.sender]) revert AlreadyClaimedPerk();

        Tier actual = memberTier(clubId, msg.sender);
        if (uint8(actual) < uint8(p.minTier)) revert InsufficientTier(actual, p.minTier);

        if (!isMember[clubId][msg.sender]) {
            isMember[clubId][msg.sender] = true;
            c.memberCount += 1;
        }
        hasClaimedPerk[clubId][perkId][msg.sender] = true;
        p.claimedCount += 1;
        c.perksClaimed += 1;

        emit PerkClaimed(clubId, perkId, msg.sender, actual);
    }

    /// @notice Casts or updates a community conviction vote weighted by capped sqrt(economicUSD).
    function castConvictionVote(uint256 clubId, Sentiment sentiment) external {
        Club storage c = clubs[clubId];
        if (!c.exists) revert ClubNotFound();
        policyGate.requireEligible(msg.sender);
        if (sentiment == Sentiment.None) revert InvalidSentiment();

        uint256 economicUsd8 = memberEconomicUsd8(clubId, msg.sender);
        uint256 power = computeVotePower(economicUsd8);
        if (power == 0) revert ZeroConvictionPower();

        if (!isMember[clubId][msg.sender]) {
            isMember[clubId][msg.sender] = true;
            c.memberCount += 1;
        }

        VoteRecord storage prev = votes[clubId][msg.sender];
        if (prev.sentiment == Sentiment.Bullish) c.bullishPower -= prev.power;
        else if (prev.sentiment == Sentiment.Neutral) c.neutralPower -= prev.power;
        else if (prev.sentiment == Sentiment.Bearish) c.bearishPower -= prev.power;

        prev.sentiment = sentiment;
        prev.power = power;

        if (sentiment == Sentiment.Bullish) c.bullishPower += power;
        else if (sentiment == Sentiment.Neutral) c.neutralPower += power;
        else c.bearishPower += power;

        emit ConvictionVoted(clubId, msg.sender, sentiment, power, economicUsd8);
    }

    /// @notice Computes raw units (wallet + unredeemed gift cards) normalized by live B20 multiplier and NAV.
    function memberEconomicUsd8(uint256 clubId, address member) public view returns (uint256) {
        Club storage c = clubs[clubId];
        if (!c.exists) revert ClubNotFound();

        IB20EquityRead eq = IB20EquityRead(c.equity);
        uint256 rawTotal = eq.balanceOf(member) + giftCards.lockedRawOfHolder(c.equity, member);
        uint256 mult = eq.multiplier();
        uint256 effectiveUnits8 = (rawTotal * mult) / MULTIPLIER_SCALE;
        // B20 effective share units are quantized to 8 decimals before NAV valuation
        // forge-lint: disable-next-line(divide-before-multiply)
        return (effectiveUnits8 * c.navUsd8) / USD_SCALE;
    }

    /// @notice Returns member conviction tier strictly from multiplier-normalized economic USD value.
    function memberTier(uint256 clubId, address member) public view returns (Tier) {
        return tierForEconomicUsd8(memberEconomicUsd8(clubId, member));
    }

    function tierForEconomicUsd8(uint256 economicUsd8) public pure returns (Tier) {
        if (economicUsd8 >= DIAMOND_MIN_USD8) return Tier.DiamondHands;
        if (economicUsd8 >= WHALE_MIN_USD8) return Tier.Whale;
        if (economicUsd8 >= HOLDER_MIN_USD8) return Tier.Holder;
        return Tier.Observer;
    }

    /// @notice Capped square-root conviction voting power: sqrt(economicUsd8 / 1e4), capped at 25,000.
    ///         Prevents single-whale capture (30 x $100 holders outvote one $1,000,000 whale).
    function computeVotePower(uint256 economicUsd8) public pure returns (uint256) {
        if (economicUsd8 < USD_SCALE) return 0;
        if (economicUsd8 >= 62_500 * USD_SCALE) return MAX_VOTE_POWER;
        uint256 p = sqrt(economicUsd8 / 1e4);
        return p > MAX_VOTE_POWER ? MAX_VOTE_POWER : p;
    }

    /// @notice Integer square root (Babylonian method) for exact deterministic JS/Solidity parity.
    function sqrt(uint256 x) public pure returns (uint256 y) {
        if (x == 0) return 0;
        uint256 z = (x + 1) / 2;
        y = x;
        while (z < y) {
            y = z;
            z = (x / z + z) / 2;
        }
    }

    /// @notice Returns live Club vs Club TVL, Gift Card Activity & Conviction Leaderboard.
    function getClubLeaderboard() external view returns (ClubLeaderboardRow[] memory rows) {
        uint256 n = clubCount;
        rows = new ClubLeaderboardRow[](n);
        for (uint256 i = 0; i < n; i++) {
            rows[i] = _buildLeaderboardRow(i + 1);
        }
    }

    /// @notice Returns a single club's live leaderboard metrics.
    function getClubLeaderboardRow(uint256 clubId) public view returns (ClubLeaderboardRow memory) {
        if (!clubs[clubId].exists) revert ClubNotFound();
        return _buildLeaderboardRow(clubId);
    }

    function _buildLeaderboardRow(uint256 clubId) internal view returns (ClubLeaderboardRow memory) {
        Club storage c = clubs[clubId];
        IB20EquityRead eq = IB20EquityRead(c.equity);
        // Read-only view over bounded registered club list
        // forge-lint: disable-next-line(calls-loop)
        uint256 mult = eq.multiplier();
        // forge-lint: disable-next-line(calls-loop)
        uint256 effSupply = eq.effectiveTotalSupply();
        // forge-lint: disable-next-line(calls-loop)
        uint256 lockedRaw = giftCards.totalLockedByEquity(c.equity);
        uint256 lockedEff = (lockedRaw * mult) / MULTIPLIER_SCALE;

        return ClubLeaderboardRow({
            clubId: clubId,
            equity: c.equity,
            name: c.name,
            // forge-lint: disable-next-line(calls-loop)
            symbol: eq.symbol(),
            navUsd8: c.navUsd8,
            multiplier18: mult,
            effectiveMarketTvlUsd8: (effSupply * c.navUsd8) / USD_SCALE,
            // B20 effective shares are quantized to 8 decimals before NAV valuation
            // forge-lint: disable-next-line(divide-before-multiply)
            lockedGiftUsd8: (lockedEff * c.navUsd8) / USD_SCALE,
            // forge-lint: disable-next-line(calls-loop)
            giftCardsMinted: giftCards.giftCountByEquity(c.equity),
            memberCount: c.memberCount,
            perksClaimed: c.perksClaimed,
            bullishPower: c.bullishPower,
            neutralPower: c.neutralPower,
            bearishPower: c.bearishPower
        });
    }
}
