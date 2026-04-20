#!/usr/bin/env python3
"""
Check contract bytecode and proxy pattern for rsETH OFT Adapter.
Also query historical state at exploit block.
"""

from web3 import Web3

ETH_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
]

RSETH_ADAPTER = "0x09C46AD4Bac4e64310cBBCe673c7Cbe824d39156"

# Exploit tx block
EXPLOIT_BLOCK = 22422822


def main():
    print("=== Contract Analysis ===\n")

    w3 = None
    for rpc in ETH_RPCS:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 15}))
            if w3.is_connected():
                print(f"Connected: {rpc}")
                break
        except:
            continue

    if not w3:
        print("Failed to connect")
        return

    addr = Web3.to_checksum_address(RSETH_ADAPTER)

    # Get bytecode
    print(f"\n--- Contract Bytecode ---")
    code = w3.eth.get_code(addr)
    print(f"Code length: {len(code)} bytes")
    print(f"First 100 bytes: {code[:100].hex()}")

    # Check for proxy patterns
    # EIP-1967 implementation slot: 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc
    impl_slot = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
    impl = w3.eth.get_storage_at(addr, impl_slot)
    print(f"\nEIP-1967 implementation slot: {impl.hex()}")

    if impl != b'\x00' * 32:
        impl_addr = "0x" + impl.hex()[-40:]
        print(f"  -> Implementation: {impl_addr}")

        # Get implementation code
        impl_code = w3.eth.get_code(Web3.to_checksum_address(impl_addr))
        print(f"  -> Implementation code length: {len(impl_code)} bytes")

    # Check admin slot
    admin_slot = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
    admin = w3.eth.get_storage_at(addr, admin_slot)
    print(f"\nEIP-1967 admin slot: {admin.hex()}")
    if admin != b'\x00' * 32:
        print(f"  -> Admin: 0x{admin.hex()[-40:]}")

    # Check beacon slot
    beacon_slot = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
    beacon = w3.eth.get_storage_at(addr, beacon_slot)
    print(f"\nEIP-1967 beacon slot: {beacon.hex()}")

    # Try reading storage slots directly for OFT state
    print("\n--- Direct Storage Reads ---")

    # Slot 0 is often owner in Ownable
    slot0 = w3.eth.get_storage_at(addr, 0)
    print(f"Slot 0: {slot0.hex()}")
    if slot0 != b'\x00' * 32:
        print(f"  -> Possible owner: 0x{slot0.hex()[-40:]}")

    # Check a few more slots
    for i in range(1, 10):
        slot = w3.eth.get_storage_at(addr, i)
        if slot != b'\x00' * 32:
            print(f"Slot {i}: {slot.hex()}")

    # For OApp, peers are stored in a mapping
    # mapping(uint32 => bytes32) public peers
    # Storage slot for mapping: keccak256(abi.encode(key, slot))

    print("\n--- Checking Peers Mapping ---")
    # Need to find the slot number for peers mapping
    # In OAppCore, peers is typically at a specific slot

    # Let's try common slots for the peers mapping
    import hashlib

    def get_mapping_slot(key, base_slot):
        """Calculate storage slot for mapping[key] at base_slot."""
        # keccak256(abi.encode(key, base_slot))
        key_padded = key.to_bytes(32, 'big')
        slot_padded = base_slot.to_bytes(32, 'big')
        combined = key_padded + slot_padded
        return Web3.keccak(combined).hex()

    sei_eid = 30320

    # Try different base slots for the peers mapping
    for base_slot in range(0, 20):
        slot = get_mapping_slot(sei_eid, base_slot)
        value = w3.eth.get_storage_at(addr, slot)
        if value != b'\x00' * 32:
            print(f"Found non-zero at base_slot {base_slot}: {value.hex()}")
            print(f"  -> Address: 0x{value.hex()[-40:]}")

    # Also check at exploit block (historical state)
    print(f"\n--- Historical State at Block {EXPLOIT_BLOCK} ---")
    try:
        # This requires archive node access
        for base_slot in range(0, 10):
            slot = get_mapping_slot(sei_eid, base_slot)
            value = w3.eth.get_storage_at(addr, slot, block_identifier=EXPLOIT_BLOCK)
            if value != b'\x00' * 32:
                print(f"At exploit block, base_slot {base_slot}: {value.hex()}")
                print(f"  -> Sei peer was: 0x{value.hex()[-40:]}")
    except Exception as e:
        print(f"Historical query failed (need archive node): {e}")


if __name__ == "__main__":
    main()
