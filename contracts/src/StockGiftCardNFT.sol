// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ClubPolicyGate} from "./ClubPolicyGate.sol";
import {ClubSvgLib} from "./ClubSvgLib.sol";

interface IB20ClubEquity {
    function symbol() external view returns (string memory);
    function multiplier() external view returns (uint256);
    function balanceOf(address account) external view returns (uint256);
    function transfer(address to, uint256 amount) external returns (bool);
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
}

interface IERC721Receiver {
    function onERC721Received(address operator, address from, uint256 tokenId, bytes calldata data)
        external
        returns (bytes4);
}

/// @title StockGiftCardNFT
/// @notice 100% on-chain dynamic SVG Giftable B20 Stock Collectible Card (ERC-721).
///         Locks underlying B20 equity, renders live multiplier-adjusted shares on-chain,
///         and converts cleanly into a soulbound commemorative stub upon redemption.
contract StockGiftCardNFT {
    enum Edition {
        Pioneer,
        SplitSurvivor,
        OrbitClub,
        DiamondBull
    }

    struct GiftCard {
        address equity;
        address sender;
        uint256 rawAmount;
        uint256 mintMultiplier;
        Edition edition;
        uint256 mintedAt;
        uint256 redeemedAt;
        bool redeemed;
        string dedication;
    }

    string public constant name = "StockClub B20 Gift Card";
    string public constant symbol = "SCLUB";
    uint256 public constant MULTIPLIER_SCALE = 1e18;
    uint256 public constant MAX_DEDICATION_LEN = 64;

    ClubPolicyGate public immutable policyGate;

    uint256 private _locked = 1;
    uint256 public nextTokenId = 1;
    uint256 public totalMinted;
    uint256 public totalRedeemed;

    mapping(uint256 => address) private _owners;
    mapping(address => uint256) private _balances;
    mapping(uint256 => address) private _tokenApprovals;
    mapping(address => mapping(address => bool)) private _operatorApprovals;

    mapping(uint256 => GiftCard) private _cards;
    mapping(address => uint256) public totalLockedByEquity;
    mapping(address => uint256) public giftCountByEquity;
    mapping(address => mapping(address => uint256)) public lockedRawOfHolder;

    error ZeroAddress();
    error ZeroAmount();
    error TokenDoesNotExist();
    error NotAuthorized();
    error InvalidDedication();
    error TransferFailed();
    error AlreadyRedeemed();
    error SoulboundRedeemedStub();
    error UnsafeRecipient();
    error ReentrancyDetected();

    modifier nonReentrant() {
        if (_locked != 1) revert ReentrancyDetected();
        _locked = 2;
        _;
        _locked = 1;
    }

    event Transfer(address indexed from, address indexed to, uint256 indexed tokenId);
    event Approval(address indexed owner, address indexed approved, uint256 indexed tokenId);
    event ApprovalForAll(address indexed owner, address indexed operator, bool approved);
    event GiftCardMinted(
        uint256 indexed tokenId,
        address indexed equity,
        address indexed recipient,
        address sender,
        uint256 rawAmount,
        Edition edition,
        string dedication
    );
    event GiftCardRedeemed(
        uint256 indexed tokenId,
        address indexed equity,
        address indexed recipient,
        uint256 rawAmount,
        uint256 effectiveSharesAtRedeem
    );

    constructor(address policyGate_) {
        if (policyGate_ == address(0)) revert ZeroAddress();
        policyGate = ClubPolicyGate(policyGate_);
    }

    function supportsInterface(bytes4 interfaceId) external pure returns (bool) {
        return interfaceId == 0x01ffc9a7 // ERC-165
            || interfaceId == 0x80ac58cd // ERC-721
            || interfaceId == 0x5b5e139f; // ERC-721 Metadata
    }

    function balanceOf(address owner) external view returns (uint256) {
        if (owner == address(0)) revert ZeroAddress();
        return _balances[owner];
    }

    function ownerOf(uint256 tokenId) public view returns (address) {
        address owner = _owners[tokenId];
        if (owner == address(0)) revert TokenDoesNotExist();
        return owner;
    }

    function getApproved(uint256 tokenId) external view returns (address) {
        if (_owners[tokenId] == address(0)) revert TokenDoesNotExist();
        return _tokenApprovals[tokenId];
    }

    function isApprovedForAll(address owner, address operator) external view returns (bool) {
        return _operatorApprovals[owner][operator];
    }

    function approve(address to, uint256 tokenId) external {
        address owner = ownerOf(tokenId);
        if (msg.sender != owner && !_operatorApprovals[owner][msg.sender]) revert NotAuthorized();
        _tokenApprovals[tokenId] = to;
        emit Approval(owner, to, tokenId);
    }

    function setApprovalForAll(address operator, bool approved) external {
        _operatorApprovals[msg.sender][operator] = approved;
        emit ApprovalForAll(msg.sender, operator, approved);
    }

    /// @notice Locks `rawAmount` of `equity` and mints an on-chain dynamic SVG Gift Card to `recipient`.
    function mintGiftCard(
        address equity,
        address recipient,
        uint256 rawAmount,
        Edition edition,
        string calldata dedication
    ) external nonReentrant returns (uint256 tokenId) {
        if (equity == address(0) || recipient == address(0)) revert ZeroAddress();
        if (rawAmount == 0) revert ZeroAmount();
        policyGate.requireEligible(msg.sender);
        policyGate.requireEligible(recipient);
        _validateDedication(dedication);

        IB20ClubEquity token = IB20ClubEquity(equity);
        uint256 mult = token.multiplier();
        tokenId = nextTokenId++;
        totalMinted++;

        _cards[tokenId] = GiftCard({
            equity: equity,
            sender: msg.sender,
            rawAmount: rawAmount,
            mintMultiplier: mult,
            edition: edition,
            mintedAt: block.timestamp,
            redeemedAt: 0,
            redeemed: false,
            dedication: dedication
        });

        totalLockedByEquity[equity] += rawAmount;
        giftCountByEquity[equity] += 1;
        lockedRawOfHolder[equity][recipient] += rawAmount;

        _owners[tokenId] = recipient;
        _balances[recipient] += 1;

        // forge-lint: disable-next-line(reentrancy-events)
        emit Transfer(address(0), recipient, tokenId);
        // forge-lint: disable-next-line(reentrancy-events)
        emit GiftCardMinted(tokenId, equity, recipient, msg.sender, rawAmount, edition, dedication);

        uint256 balBefore = token.balanceOf(address(this));
        // Protected by nonReentrant lock and strict CEI state updates above
        // forge-lint: disable-next-line(reentrancy-no-eth)
        bool ok = token.transferFrom(msg.sender, address(this), rawAmount);
        uint256 balAfter = token.balanceOf(address(this));
        if (!ok || balAfter - balBefore != rawAmount) revert TransferFailed();
    }

    /// @notice Unwraps and claims the underlying B20 equity, turning this NFT into a soulbound stub.
    function redeemGiftCard(uint256 tokenId) external nonReentrant returns (uint256 rawAmount) {
        address owner = ownerOf(tokenId);
        if (msg.sender != owner) revert NotAuthorized();
        policyGate.requireEligible(msg.sender);

        GiftCard storage card = _cards[tokenId];
        if (card.redeemed) revert AlreadyRedeemed();

        rawAmount = card.rawAmount;
        address equity = card.equity;
        uint256 mult = IB20ClubEquity(equity).multiplier();
        uint256 effectiveShares = (rawAmount * mult) / MULTIPLIER_SCALE;

        card.redeemed = true;
        card.redeemedAt = block.timestamp;
        totalRedeemed++;
        totalLockedByEquity[equity] -= rawAmount;
        lockedRawOfHolder[equity][owner] -= rawAmount;
        delete _tokenApprovals[tokenId];

        // forge-lint: disable-next-line(reentrancy-events)
        emit GiftCardRedeemed(tokenId, equity, owner, rawAmount, effectiveShares);

        // Protected by nonReentrant lock and strict CEI state updates above
        // forge-lint: disable-next-line(reentrancy-no-eth)
        bool ok = IB20ClubEquity(equity).transfer(owner, rawAmount);
        if (!ok) revert TransferFailed();
    }

    function transferFrom(address from, address to, uint256 tokenId) public {
        address owner = ownerOf(tokenId);
        if (from != owner) revert NotAuthorized();
        if (to == address(0)) revert ZeroAddress();
        if (
            msg.sender != owner && _tokenApprovals[tokenId] != msg.sender && !_operatorApprovals[owner][msg.sender]
        ) {
            revert NotAuthorized();
        }

        GiftCard storage card = _cards[tokenId];
        if (card.redeemed) revert SoulboundRedeemedStub();
        policyGate.requireEligible(to);

        delete _tokenApprovals[tokenId];
        unchecked {
            _balances[from] -= 1;
            _balances[to] += 1;
        }
        _owners[tokenId] = to;

        lockedRawOfHolder[card.equity][from] -= card.rawAmount;
        lockedRawOfHolder[card.equity][to] += card.rawAmount;

        emit Transfer(from, to, tokenId);
    }

    function safeTransferFrom(address from, address to, uint256 tokenId) external {
        safeTransferFrom(from, to, tokenId, "");
    }

    function safeTransferFrom(address from, address to, uint256 tokenId, bytes memory data) public {
        transferFrom(from, to, tokenId);
        if (to.code.length > 0) {
            bytes4 retval = IERC721Receiver(to).onERC721Received(msg.sender, from, tokenId, data);
            if (retval != IERC721Receiver.onERC721Received.selector) revert UnsafeRecipient();
        }
    }

    function getGiftCard(uint256 tokenId) external view returns (GiftCard memory) {
        if (_owners[tokenId] == address(0)) revert TokenDoesNotExist();
        return _cards[tokenId];
    }

    /// @notice Returns live multiplier-normalized B20 economic shares locked in `tokenId`.
    function liveEffectiveShares(uint256 tokenId) public view returns (uint256) {
        if (_owners[tokenId] == address(0)) revert TokenDoesNotExist();
        GiftCard storage card = _cards[tokenId];
        uint256 mult = IB20ClubEquity(card.equity).multiplier();
        return (card.rawAmount * mult) / MULTIPLIER_SCALE;
    }

    /// @notice Returns the raw on-chain SVG string for `tokenId`.
    function renderSvg(uint256 tokenId) external view returns (string memory) {
        return ClubSvgLib.buildSvg(_renderParams(tokenId));
    }

    /// @notice Returns 100% on-chain Base64 JSON metadata containing the live dynamic SVG card.
    function tokenURI(uint256 tokenId) external view returns (string memory) {
        return ClubSvgLib.buildTokenURI(_renderParams(tokenId));
    }

    function _renderParams(uint256 tokenId) internal view returns (ClubSvgLib.CardRenderParams memory) {
        if (_owners[tokenId] == address(0)) revert TokenDoesNotExist();
        GiftCard storage card = _cards[tokenId];
        IB20ClubEquity token = IB20ClubEquity(card.equity);
        uint256 mult = token.multiplier();
        return ClubSvgLib.CardRenderParams({
            tokenId: tokenId,
            symbol: token.symbol(),
            effectiveShares8: (card.rawAmount * mult) / MULTIPLIER_SCALE,
            rawUnits8: card.rawAmount,
            multiplier18: mult,
            edition: uint8(card.edition),
            redeemed: card.redeemed,
            dedication: card.dedication
        });
    }

    function _validateDedication(string calldata dedication) internal pure {
        bytes memory b = bytes(dedication);
        bool valid = b.length <= MAX_DEDICATION_LEN;
        for (uint256 i = 0; i < b.length && valid; i++) {
            uint8 ch = uint8(b[i]);
            if (
                ch < 0x20 || ch > 0x7E || ch == 0x3C || ch == 0x3E || ch == 0x22 || ch == 0x26 || ch == 0x5C
                    || ch == 0x27
            ) {
                valid = false;
            }
        }
        if (!valid) revert InvalidDedication();
    }
}
