#!/bin/bash
# Run the data-only canonical investigation pipeline in sequence.

set -e

# Activate venv
source venv/bin/activate

echo "=== Kelp rsETH / LayerZero / Aave Investigation (Data Only) ==="
echo ""

echo "[1/8] Decoding canonical exploit packet..."
python code/decoders/canonical_packet.py
echo ""

echo "[2/8] Validating Unichain source evidence..."
python code/collectors/canonical_source_validation.py
echo ""

echo "[3/8] Extracting directional route security config..."
python code/collectors/canonical_routes.py
echo ""

echo "[4/8] Reconstructing attacker flows..."
python code/analyzers/canonical_flows.py
echo ""

echo "[5/8] Recomputing Aave scenario exposure..."
python code/analyzers/canonical_lending.py
echo ""

echo "[6/8] Refreshing current money status..."
python code/analyzers/current_money_status.py
echo ""

echo "[7/8] Decoding selected money-flow paths..."
python code/analyzers/decode_money_flow_paths.py
echo ""

echo "[8/8] Tracking post-consolidation Ethereum exit branch..."
python code/analyzers/track_eth_exit_branch.py
echo ""

echo "=== Investigation Complete ==="
echo "Authoritative outputs saved under artifacts/"
