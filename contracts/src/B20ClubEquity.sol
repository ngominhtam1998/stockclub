// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title B20ClubEquity
/// @notice B20-compliant testnet tokenized equity (decimals = 8, 1e18 multiplier)
///         mirroring Coinbase Base Mainnet B20 equities (ANTc, NVDAc, SPCXc, SNDKc).
contract B20ClubEquity {
    uint8 public constant decimals = 8;
    uint256 public constant MULTIPLIER_SCALE = 1e18;

    string public name;
    string public symbol;
    address public owner;

    uint256 public totalSupply;
    uint256 public multiplier;

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    error Unauthorized();
    error ZeroAddress();
    error InvalidMultiplier();
    error InsufficientBalance();
    error InsufficientAllowance();

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event MultiplierUpdated(uint256 indexed oldMultiplier, uint256 indexed newMultiplier);

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized();
        _;
    }

    constructor(string memory name_, string memory symbol_, uint256 initialMultiplier_, address initialOwner) {
        if (initialOwner == address(0)) revert ZeroAddress();
        if (initialMultiplier_ == 0) revert InvalidMultiplier();
        name = name_;
        symbol = symbol_;
        multiplier = initialMultiplier_;
        owner = initialOwner;
        emit MultiplierUpdated(0, initialMultiplier_);
    }

    function mint(address to, uint256 rawAmount) external onlyOwner {
        if (to == address(0)) revert ZeroAddress();
        totalSupply += rawAmount;
        balanceOf[to] += rawAmount;
        emit Transfer(address(0), to, rawAmount);
    }

    /// @notice Updates the corporate-action multiplier (splits, reinvested dividends).
    function applyMultiplier(uint256 newMultiplier) external onlyOwner {
        if (newMultiplier == 0) revert InvalidMultiplier();
        uint256 old = multiplier;
        multiplier = newMultiplier;
        emit MultiplierUpdated(old, newMultiplier);
    }

    /// @notice Returns multiplier-normalized economic balance in 8-decimal share units.
    function effectiveBalanceOf(address account) external view returns (uint256) {
        return (balanceOf[account] * multiplier) / MULTIPLIER_SCALE;
    }

    /// @notice Converts raw token units to multiplier-normalized economic share units.
    function effectiveAmount(uint256 rawAmount) external view returns (uint256) {
        return (rawAmount * multiplier) / MULTIPLIER_SCALE;
    }

    /// @notice Returns multiplier-normalized total economic supply.
    function effectiveTotalSupply() external view returns (uint256) {
        return (totalSupply * multiplier) / MULTIPLIER_SCALE;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        if (spender == address(0)) revert ZeroAddress();
        allowance[msg.sender][spender] = amount;
        emit Approval(msg.sender, spender, amount);
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        return _transfer(msg.sender, to, amount);
    }

    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        uint256 allowed = allowance[from][msg.sender];
        if (allowed != type(uint256).max) {
            if (allowed < amount) revert InsufficientAllowance();
            unchecked {
                allowance[from][msg.sender] = allowed - amount;
            }
        }
        return _transfer(from, to, amount);
    }

    function _transfer(address from, address to, uint256 amount) internal returns (bool) {
        if (to == address(0)) revert ZeroAddress();
        uint256 bal = balanceOf[from];
        if (bal < amount) revert InsufficientBalance();
        unchecked {
            balanceOf[from] = bal - amount;
        }
        balanceOf[to] += amount;
        emit Transfer(from, to, amount);
        return true;
    }
}
