# DeepTruth: Forensic Cross-Domain Due Diligence Benchmark

[![Status](https://shields.io)]()
[![Python](https://shields.io)]()
[![License](https://shields.io)]()

**DeepTruth** is a forensic due diligence benchmark evaluating AI agents on cross-domain verification across deep-tech and industrial Virtual Data Rooms (VDRs).

Unlike single-document financial QA, DeepTruth tests whether agents act as **forensic truth-seekers**—reconciling financial models (`.xlsx`), pitch decks (`.pdf`), engineering test logs (`.csv`/`.pdf`), supplier bills of materials (BOMs), and regulatory compliance schedules to uncover planted technical-financial discrepancies.

## Forensic Fault Taxonomies
1. **Physical / Thermodynamic Impossibility:** Financial throughput or efficiency claims exceeding material or physical bounds.
2. **Hidden CapEx & Compliance Omission:** DCF models omitting mandatory statutory, environmental, or engineering CapEx.
3. **BOM-to-Margin Mismatch:** Unit-cost discrepancies between supplier quotes and financial COGS schedules.
4. **Scale-Up Bottleneck Hallucination:** Linear revenue projections ignoring curing, fabrication, or permitting lead times.
5. **Clean Control VDRs (15%):** Contamination-free deal rooms with zero planted faults to measure false-positive hallucination rates.

## Repository Layout
- `deeptruth/schema.py` — Pydantic data models for VDR manifests, planted faults, and structured IC audit submissions.
- `deeptruth/verifier.py` — Deterministic Python verification engine (`deeptruth-eval`) computing Fault F1, Citation Grounding Accuracy, Valuation MAPE, and Clean-VDR False-Positive Rate.
- `examples/vdr_001_solid_state_storage/` — Sample synthetic VDR ground-truth manifest and reference agent audit output.

## Quickstart
```bash
pip install pydantic
python -m deeptruth.verifier \
  --ground-truth examples/vdr_001_solid_state_storage/ground_truth.json \
  --submission examples/vdr_001_solid_state_storage/sample_agent_submission.json
