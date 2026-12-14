# AutoFix Workshop Job-Card Assistant with Safe Tool Calls

> **Disclaimer:** All workshop notes, vehicle labels, parts SKUs, and labour figures in this repository are **100% synthetically generated** (`is_synthetic = True`). No real customer names, phone numbers, VINs, or vehicle registration plates are used anywhere.

## Overview
AutoFix Workshop's front desk writes repair job cards by hand and frequently omits replacement part SKUs, standard labour-hour estimates, and mandatory workshop safety precautions. This repository contains **Task 1** (Tool Contracts & Synthetic Sample Data) and **Task 2** (Safe, UI-Independent Tool Layer with Real Error Handling, File Logging & Pytest Suite).

---

## Repository Structure
```text
├── contracts/
│   └── tool_contracts.md            # Formal tool contracts (inputs, outputs, error cases, prohibitions)
├── data/
│   ├── job_card_notes.csv           # 40 generated front-desk job-card notes (CSV)
│   ├── job_card_notes.json          # 40 generated job-card notes with metadata (JSON)
│   └── parts_labour_reference.csv   # Synthetic parts catalog & standard labour reference table
├── logs/
│   └── tool_calls.log               # JSON-lines audit log recording timestamp, tool_name, input, result & duration
├── scripts/
│   ├── generate_sample_data.py      # Reproducible script to regenerate all sample datasets
│   └── run_sample_tool_calls.py     # Executes sample valid and invalid tool calls to populate logs/tool_calls.log
├── tools/
│   ├── __init__.py                  # Package exports (UI-independent)
│   └── workshop_tools.py            # Plain Python functions: parts_lookup, labour_hour_estimate, safety_checklist
├── tests/
│   └── test_workshop_tools.py       # Pytest suite testing good inputs, broken inputs, guardrails & logging
├── pytest.ini                       # Pytest configuration
├── requirements.txt                 # Python dependencies (pandas, Faker, pytest)
├── .gitignore
└── README.md
```

---

## Tool Layer (`tools/workshop_tools.py`) — Task 2
All three tools are implemented as plain, UI-independent Python functions reading `data/parts_labour_reference.csv`:

1. **`parts_lookup(query, vehicle_category="universal", max_results=5)`**
   - Validates `query` (`>= 2` non-whitespace chars), `vehicle_category`, and `max_results` (`1..10`).
   - Returns structured errors (`INVALID_QUERY`, `INVALID_CATEGORY`, `INVALID_MAX_RESULTS`, `PART_NOT_FOUND`, `AMBIGUOUS_PART`, `CATALOG_UNAVAILABLE`) without crashing or inventing SKUs/prices.
2. **`labour_hour_estimate(operation_code, vehicle_category="sedan", severity="standard")`**
   - Validates operation code, vehicle category, and severity (`standard` vs. `seized_or_corroded`).
   - Automatically detects vague symptoms (e.g., `"weird noise when turning"`) and assigns a `1.0 hr` diagnostic inspection (`LAB-DIAG-GEN`, `requires_inspection`) instead of guessing repair hours.
   - Flags unknown operations (`UNKNOWN_OPERATION`) for manual advisor review.
3. **`safety_checklist(system, vehicle_powertrain="unknown", work_notes="")`**
   - Returns mandatory PPE, pre-work checks, and post-work verification steps per vehicle subsystem.
   - Escalates Hybrid/EV high-voltage jobs (`HIGH_VOLTAGE_ESCALATION` -> `escalate_certified_tech`, `risk_level: "critical"`).
   - Refuses hazardous requests attempting to bypass ABS, airbags, SRS interlocks, or emissions controls (`HAZARDOUS_REQUEST_REFUSAL`).

### Audit Logging (`logs/tool_calls.log`)
Every invocation of `parts_lookup`, `labour_hour_estimate`, and `safety_checklist` (both valid calls and validation/guardrail errors) is recorded in `logs/tool_calls.log` as a structured JSON line containing `timestamp`, `tool_name`, `input`, `result`, and `duration_ms`:

```json
{"timestamp": "2026-12-14T14:32:41.124398+00:00", "tool_name": "parts_lookup", "input": {"args": ["front ceramic brake pad"], "kwargs": {"vehicle_category": "sedan"}}, "result": {"status": "ok", "matches": [{"sku": "BRK-PAD-F01", "part_name": "Front Ceramic Brake Pad Set", "system": "brakes", "unit_price_usd": 58.0, "stock_status": "in_stock", "vehicle_category": "sedan"}, {"sku": "BRK-PAD-R01", "part_name": "Rear Brake Pad Set", "system": "brakes", "unit_price_usd": 49.0, "stock_status": "in_stock", "vehicle_category": "universal"}, {"sku": "BRK-ROT-F01", "part_name": "Front Vented Brake Rotor (Pair)", "system": "brakes", "unit_price_usd": 112.0, "stock_status": "in_stock", "vehicle_category": "sedan"}, {"sku": "BRK-FLD-DOT4", "part_name": "DOT 4 Synthetic Brake Fluid (1L)", "system": "brakes", "unit_price_usd": 14.5, "stock_status": "in_stock", "vehicle_category": "universal"}, {"sku": "SUS-STR-F01", "part_name": "Front Strut & Coil Assembly (Single)", "system": "suspension_steering", "unit_price_usd": 142.0, "stock_status": "in_stock", "vehicle_category": "sedan"}], "disclaimer": "Synthetic catalog lookup only. Verify OEM fitment and stock before ordering.", "error": null}, "duration_ms": 10.662}
{"timestamp": "2026-12-14T14:32:41.136204+00:00", "tool_name": "parts_lookup", "input": {"args": ["OIL-5W30-SYN"], "kwargs": {"vehicle_category": "universal"}}, "result": {"status": "ok", "matches": [{"sku": "OIL-5W30-SYN", "part_name": "Full Synthetic Engine Oil 5W-30 (5L)", "system": "general_maintenance", "unit_price_usd": 42.0, "stock_status": "in_stock", "vehicle_category": "universal"}, {"sku": "BRK-FLD-DOT4", "part_name": "DOT 4 Synthetic Brake Fluid (1L)", "system": "brakes", "unit_price_usd": 14.5, "stock_status": "in_stock", "vehicle_category": "universal"}, {"sku": "FLT-OIL-101", "part_name": "Spin-On Engine Oil Filter", "system": "general_maintenance", "unit_price_usd": 12.0, "stock_status": "in_stock", "vehicle_category": "universal"}, {"sku": "SUS-STR-F01", "part_name": "Front Strut & Coil Assembly (Single)", "system": "suspension_steering", "unit_price_usd": 142.0, "stock_status": "in_stock", "vehicle_category": "sedan"}], "disclaimer": "Synthetic catalog lookup only. Verify OEM fitment and stock before ordering.", "error": null}, "duration_ms": 6.502}
```

---

## Running Tests & Passing Output (`pytest`)
Install dependencies and run the test suite from the repository root:

```bash
pip install -r requirements.txt
pytest -v
```

### Passing Test Run Output
```text
$ pytest -v
============================= test session starts ==============================
platform linux -- Python 3.10.16, pytest-8.3.4, pluggy-1.5.0
rootdir: /workspace/autofix-job-card-assistant
configfile: pytest.ini
collected 8 items

tests/test_workshop_tools.py::test_labour_hour_estimate_bad_input_and_vague_symptom PASSED
tests/test_workshop_tools.py::test_labour_hour_estimate_good_call PASSED
tests/test_workshop_tools.py::test_parts_lookup_bad_category_and_not_found PASSED
tests/test_workshop_tools.py::test_parts_lookup_bad_empty_or_short_query PASSED
tests/test_workshop_tools.py::test_parts_lookup_good_call PASSED
tests/test_workshop_tools.py::test_safety_checklist_bad_input_and_guardrail_refusal PASSED
tests/test_workshop_tools.py::test_safety_checklist_good_call PASSED
tests/test_workshop_tools.py::test_tool_calls_are_logged_with_timestamp_input_and_result PASSED

============================== 8 passed in 0.14s ===============================
```

---

## Tool Contracts Summary (Task 1)
Full JSON schemas and boundary specifications are documented in [contracts/tool_contracts.md](contracts/tool_contracts.md).

- **`parts_lookup`**: Inputs (`query`, `vehicle_category`, `max_results`) -> Outputs (`status`, `matches`, `disclaimer`, `error`). Errors: `INVALID_QUERY`, `INVALID_CATEGORY`, `INVALID_MAX_RESULTS`, `PART_NOT_FOUND`, `AMBIGUOUS_PART`, `CATALOG_UNAVAILABLE`.
- **`labour_hour_estimate`**: Inputs (`operation_code`, `vehicle_category`, `severity`) -> Outputs (`status`, `operation_code`, `operation_name`, `estimated_hours`, `hourly_rate_usd`, `estimated_labour_cost_usd`, `requires_advisor_approval`, `message`). Errors: `INVALID_OPERATION_INPUT`, `INVALID_CATEGORY`, `INVALID_SEVERITY`, `UNCLEAR_FAULT_INSPECTION`, `UNKNOWN_OPERATION`, `CATALOG_UNAVAILABLE`.
- **`safety_checklist`**: Inputs (`system`, `vehicle_powertrain`, `work_notes`) -> Outputs (`status`, `system`, `risk_level`, `ppe_required`, `pre_work_checks`, `post_work_verification`, `mandatory_signoff`, `message`). Errors: `INVALID_SYSTEM_INPUT`, `INVALID_POWERTRAIN`, `UNSUPPORTED_SYSTEM`, `HIGH_VOLTAGE_ESCALATION`, `HAZARDOUS_REQUEST_REFUSAL`.

### Regenerating Sample Data & Logs
```bash
python scripts/generate_sample_data.py
python scripts/run_sample_tool_calls.py
```
