#!/bin/bash
# Run the canonical investigation pipeline in sequence.

set -e

# Activate venv
source venv/bin/activate

echo "=== Kelp rsETH / LayerZero / Aave Investigation ==="
echo ""

echo "[1/7] Decoding canonical exploit packet..."
python code/decoders/canonical_packet.py
echo ""

echo "[2/7] Validating Unichain source evidence..."
python code/collectors/canonical_source_validation.py
echo ""

echo "[3/7] Extracting directional route security config..."
python code/collectors/canonical_routes.py
echo ""

echo "[4/7] Reconstructing attacker flows..."
python code/analyzers/canonical_flows.py
echo ""

echo "[5/7] Recomputing Aave scenario exposure..."
python code/analyzers/canonical_lending.py
echo ""

echo "[6/7] Rendering forensic report..."
python code/reporting/generate_incident_report.py
echo ""

echo "[7/7] Running report QA..."
python code/reporting/report_qa.py
echo ""

echo "=== Investigation Complete ==="
echo "Authoritative outputs saved to artifacts/ and REPORT_rsETH_Incident_2026.md"
