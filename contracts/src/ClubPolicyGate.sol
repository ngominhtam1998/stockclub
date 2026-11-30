// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title ClubPolicyGate
/// @notice On-chain Non-US eligibility gate for StockClub on Base Sepolia.
///         US addresses are permanently blocked; unattested addresses are rejected.
contract ClubPolicyGate {
    bytes2 public constant US_CODE = "US";

    address public owner;

    mapping(address => bytes2) public jurisdictionOf;
    mapping(address => bool) public isEligible;
    mapping(address => bool) public isUsBlocked;

    error Unauthorized();
    error ZeroAddress();
    error InvalidJurisdiction();
    error UsJurisdictionBlocked();

    event MemberAttested(address indexed account, bytes2 indexed countryCode);
    event MemberRevoked(address indexed account);
    event UsAddressPermanentlyBlocked(address indexed account);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    constructor(address initialOwner) {
        if (initialOwner == address(0)) revert ZeroAddress();
        owner = initialOwner;
        emit OwnershipTransferred(address(0), initialOwner);
    }

    function transferOwnership(address newOwner) external onlyOwner {
        if (newOwner == address(0)) revert ZeroAddress();
        address prev = owner;
        owner = newOwner;
        emit OwnershipTransferred(prev, newOwner);
    }

    /// @notice Attests a non-US account with an ISO-3166 alpha-2 code (e.g., "SG", "VN", "GB", "JP").
    function attestMember(address account, bytes2 countryCode) external onlyOwner {
        if (account == address(0)) revert ZeroAddress();
        if (countryCode == bytes2(0)) revert InvalidJurisdiction();
        if (countryCode == US_CODE || isUsBlocked[account]) revert UsJurisdictionBlocked();

        jurisdictionOf[account] = countryCode;
        isEligible[account] = true;
        emit MemberAttested(account, countryCode);
    }

    /// @notice Permanently blocks a US address on-chain. Cannot be reversed.
    function flagUsAddress(address account) external onlyOwner {
        if (account == address(0)) revert ZeroAddress();
        isUsBlocked[account] = true;
        isEligible[account] = false;
        jurisdictionOf[account] = US_CODE;
        emit UsAddressPermanentlyBlocked(account);
    }

    /// @notice Revokes non-US eligibility (does not unblock US-flagged addresses).
    function revokeMember(address account) external onlyOwner {
        if (account == address(0)) revert ZeroAddress();
        isEligible[account] = false;
        emit MemberRevoked(account);
    }

    /// @notice Reverts with UsJurisdictionBlocked() if account is US-blocked or unattested.
    function requireEligible(address account) external view {
        if (isUsBlocked[account] || !isEligible[account] || jurisdictionOf[account] == US_CODE) {
            revert UsJurisdictionBlocked();
        }
    }

    function checkEligible(address account) external view returns (bool) {
        return !isUsBlocked[account] && isEligible[account] && jurisdictionOf[account] != US_CODE;
    }
}
