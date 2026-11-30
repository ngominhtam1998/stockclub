// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title ClubSvgLib
/// @notice Zero-dependency RFC-4648 Base64 encoder, fixed-point decimal formatter,
///         and 100% on-chain SVG collectible card renderer for StockGiftCardNFT.
library ClubSvgLib {
    bytes internal constant TABLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

    struct CardRenderParams {
        uint256 tokenId;
        string symbol;
        uint256 effectiveShares8;
        uint256 rawUnits8;
        uint256 multiplier18;
        uint8 edition;
        bool redeemed;
        string dedication;
    }

    function encodeBase64(bytes memory data) internal pure returns (string memory) {
        uint256 len = data.length;
        if (len == 0) return "";

        uint256 encodedLen = ((len + 2) / 3) << 2;
        bytes memory result = new bytes(encodedLen);
        bytes memory table = TABLE;

        assembly {
            let tablePtr := add(table, 1)
            let resultPtr := add(result, 32)
            let dataPtr := data
            let endPtr := add(data, len)

            for {} lt(dataPtr, endPtr) {} {
                dataPtr := add(dataPtr, 3)
                let input := mload(dataPtr)

                mstore8(resultPtr, mload(add(tablePtr, and(shr(18, input), 0x3F))))
                resultPtr := add(resultPtr, 1)
                mstore8(resultPtr, mload(add(tablePtr, and(shr(12, input), 0x3F))))
                resultPtr := add(resultPtr, 1)
                mstore8(resultPtr, mload(add(tablePtr, and(shr(6, input), 0x3F))))
                resultPtr := add(resultPtr, 1)
                mstore8(resultPtr, mload(add(tablePtr, and(input, 0x3F))))
                resultPtr := add(resultPtr, 1)
            }

            switch mod(len, 3)
            case 1 { mstore(sub(resultPtr, 2), shl(240, 0x3d3d)) }
            case 2 { mstore(sub(resultPtr, 1), shl(248, 0x3d)) }
        }

        return string(result);
    }

    function toString(uint256 value) internal pure returns (string memory) {
        if (value == 0) return "0";
        uint256 temp = value;
        uint256 digits = 0;
        while (temp != 0) {
            digits++;
            temp /= 10;
        }
        bytes memory buffer = new bytes(digits);
        while (value != 0) {
            digits--;
            // casting to 'uint8' is safe because 48 + (value % 10) is in [48, 57]
            // forge-lint: disable-next-line(unsafe-typecast)
            buffer[digits] = bytes1(uint8(48 + (value % 10)));
            value /= 10;
        }
        return string(buffer);
    }

    /// @notice Formats a scaled integer (e.g. 1e8 or 1e18) with `showDecimals` fractional digits.
    function formatScaled(uint256 value, uint8 scaleDecimals, uint8 showDecimals) internal pure returns (string memory) {
        uint256 unit = 10 ** scaleDecimals;
        uint256 whole = value / unit;
        if (showDecimals == 0) return toString(whole);

        uint256 frac = (value % unit) / (10 ** (scaleDecimals - showDecimals));

        bytes memory fracBuf = new bytes(showDecimals);
        for (uint256 i = showDecimals; i > 0; i--) {
            // casting to 'uint8' is safe because 48 + (frac % 10) is in [48, 57]
            // forge-lint: disable-next-line(unsafe-typecast)
            fracBuf[i - 1] = bytes1(uint8(48 + (frac % 10)));
            frac /= 10;
        }
        return string.concat(toString(whole), ".", string(fracBuf));
    }

    function editionLabel(uint8 edition) internal pure returns (string memory) {
        if (edition == 0) return "PIONEER";
        if (edition == 1) return "SPLIT SURVIVOR";
        if (edition == 2) return "ORBIT CLUB";
        return "DIAMOND BULL";
    }

    function editionPalette(uint8 edition)
        internal
        pure
        returns (string memory c1, string memory c2, string memory c3, string memory accent)
    {
        if (edition == 0) return ("#0B102E", "#1D4ED8", "#7C3AED", "#38BDF8");
        if (edition == 1) return ("#1C092F", "#A21CAF", "#F97316", "#FDE047");
        if (edition == 2) return ("#060A1E", "#1E1B4B", "#0891B2", "#22D3EE");
        return ("#071A24", "#0F766E", "#4F46E5", "#5EEAD4");
    }

    function buildSvg(CardRenderParams memory p) internal pure returns (string memory) {
        (string memory c1, string memory c2, string memory c3, string memory accent) = editionPalette(p.edition);
        string memory edName = editionLabel(p.edition);
        string memory effStr = formatScaled(p.effectiveShares8, 8, 4);
        string memory multStr = formatScaled(p.multiplier18, 18, 4);
        string memory statusText = p.redeemed ? "REDEEMED - SOULBOUND STUB" : "ACTIVE GIFT - REDEEMABLE";
        string memory statusColor = p.redeemed ? "#FBBF24" : "#34D399";
        string memory note = bytes(p.dedication).length == 0 ? "Gifted on Base via StockClub" : p.dedication;

        string memory head = string.concat(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 260" width="420" height="260">',
            "<defs>",
            '<linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">',
            '<stop offset="0%" stop-color="', c1, '"/>',
            '<stop offset="55%" stop-color="', c2, '"/>',
            '<stop offset="100%" stop-color="', c3, '"/>',
            "</linearGradient>",
            '<linearGradient id="foil" x1="0%" y1="0%" x2="100%" y2="0%">',
            '<stop offset="0%" stop-color="', accent, '" stop-opacity="0.35"/>',
            '<stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.12"/>',
            '<stop offset="100%" stop-color="', accent, '" stop-opacity="0.45"/>',
            "</linearGradient>",
            "</defs>"
        );

        string memory frame = string.concat(
            '<rect width="420" height="260" rx="22" fill="url(#bg)"/>',
            '<rect x="8" y="8" width="404" height="244" rx="16" fill="none" stroke="url(#foil)" stroke-width="2"/>',
            '<circle cx="366" cy="48" r="56" fill="', accent, '" fill-opacity="0.14"/>',
            '<circle cx="52" cy="222" r="46" fill="#FFFFFF" fill-opacity="0.06"/>',
            '<text x="24" y="34" fill="#E2E8F0" font-family="monospace" font-size="11" font-weight="700" letter-spacing="1.6">STOCKCLUB // BASE B20</text>',
            '<rect x="256" y="18" width="140" height="22" rx="11" fill="#0B1120" fill-opacity="0.58" stroke="', accent, '" stroke-opacity="0.7"/>',
            '<text x="326" y="33" text-anchor="middle" fill="', accent, '" font-family="sans-serif" font-size="10" font-weight="700">', edName, "</text>"
        );

        string memory hero = string.concat(
            '<text x="24" y="88" fill="#FFFFFF" font-family="sans-serif" font-size="34" font-weight="800">$', p.symbol, "</text>",
            '<text x="24" y="122" fill="', accent, '" font-family="monospace" font-size="22" font-weight="700">', effStr, " shares</text>",
            '<text x="24" y="142" fill="#CBD5E1" font-family="monospace" font-size="11">LIVE B20 MULTIPLIER: ', multStr, "x</text>",
            '<rect x="24" y="158" width="372" height="44" rx="10" fill="#090D1F" fill-opacity="0.52" stroke="#FFFFFF" stroke-opacity="0.14"/>',
            '<text x="36" y="185" fill="#F8FAFC" font-family="sans-serif" font-size="13">&quot;', note, "&quot;</text>"
        );

        string memory foot = string.concat(
            '<rect x="24" y="216" width="248" height="24" rx="12" fill="#090D1F" fill-opacity="0.65" stroke="', statusColor, '" stroke-opacity="0.75"/>',
            '<circle cx="40" cy="228" r="4.5" fill="', statusColor, '"/>',
            '<text x="52" y="232" fill="', statusColor, '" font-family="monospace" font-size="10" font-weight="700">', statusText, "</text>",
            '<text x="396" y="232" text-anchor="end" fill="#E2E8F0" font-family="monospace" font-size="12" font-weight="700">#', toString(p.tokenId), "</text>",
            "</svg>"
        );

        return string.concat(head, frame, hero, foot);
    }

    function buildTokenURI(CardRenderParams memory p) internal pure returns (string memory) {
        string memory svg = buildSvg(p);
        string memory svgB64 = encodeBase64(bytes(svg));
        string memory edName = editionLabel(p.edition);
        string memory effStr = formatScaled(p.effectiveShares8, 8, 4);
        string memory rawStr = formatScaled(p.rawUnits8, 8, 4);
        string memory multStr = formatScaled(p.multiplier18, 18, 4);
        string memory statusStr = p.redeemed ? "Redeemed Soulbound Stub" : "Active Redeemable Gift";

        string memory json = string.concat(
            '{"name":"StockClub Gift #', toString(p.tokenId), " ($", p.symbol, ')",',
            '"description":"100% on-chain dynamic B20 Stock Gift Card on Base Sepolia. Live economic balance auto-adjusts with corporate-action multipliers.",',
            '"image":"data:image/svg+xml;base64,', svgB64, '",',
            '"attributes":[',
            '{"trait_type":"Ticker","value":"', p.symbol, '"},',
            '{"trait_type":"Edition","value":"', edName, '"},',
            '{"trait_type":"Status","value":"', statusStr, '"},',
            '{"trait_type":"Effective B20 Shares","value":"', effStr, '"},',
            '{"trait_type":"Raw Units","value":"', rawStr, '"},',
            '{"trait_type":"Live Multiplier","value":"', multStr, 'x"}',
            "]}"
        );

        return string.concat("data:application/json;base64,", encodeBase64(bytes(json)));
    }
}
