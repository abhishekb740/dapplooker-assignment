from __future__ import annotations

import re

_EVM_ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")


def assert_valid_evm_address(wallet: str) -> str:
    w = wallet.strip()
    if not _EVM_ADDRESS_RE.match(w):
        raise ValueError("invalid_wallet")
    return w
