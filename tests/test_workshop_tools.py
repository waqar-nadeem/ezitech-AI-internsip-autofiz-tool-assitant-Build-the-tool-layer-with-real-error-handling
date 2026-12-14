"""
Pytest test suite for AutoFix Workshop Tool Layer (Task 2).

Covers valid ("good") calls, invalid/broken inputs ("bad" calls), edge cases,
and structured file logging verification across all three tools:
- parts_lookup
- labour_hour_estimate
- safety_checklist
"""

import json
from pathlib import Path
import pytest

from tools.workshop_tools import (
    parts_lookup,
    labour_hour_estimate,
    safety_checklist,
)


# ---------------------------------------------------------------------------
# 1. parts_lookup tests
# ---------------------------------------------------------------------------
def test_parts_lookup_good_call(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"
    res = parts_lookup("front ceramic brake pad", vehicle_category="sedan", log_path=log_file)

    assert res["status"] == "ok"
    assert res["error"] is None
    assert len(res["matches"]) >= 1
    assert res["matches"][0]["sku"] == "BRK-PAD-F01"
    assert res["matches"][0]["unit_price_usd"] == 58.0


def test_parts_lookup_bad_empty_or_short_query(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"
    res = parts_lookup(" ", vehicle_category="sedan", log_path=log_file)

    assert res["status"] == "error"
    assert res["matches"] == []
    assert res["error"]["code"] == "INVALID_QUERY"
    assert "non-empty string" in res["error"]["message"]


def test_parts_lookup_bad_category_and_not_found(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"
    bad_cat = parts_lookup("brake pad", vehicle_category="spaceship", log_path=log_file)
    assert bad_cat["status"] == "error"
    assert bad_cat["error"]["code"] == "INVALID_CATEGORY"

    missing = parts_lookup("flux capacitor", vehicle_category="sedan", log_path=log_file)
    assert missing["status"] == "not_found"
    assert missing["error"]["code"] == "PART_NOT_FOUND"


# ---------------------------------------------------------------------------
# 2. labour_hour_estimate tests
# ---------------------------------------------------------------------------
def test_labour_hour_estimate_good_call(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"
    res = labour_hour_estimate("BRK-PAD-F01", vehicle_category="sedan", severity="standard", log_path=log_file)

    assert res["status"] == "ok"
    assert res["operation_code"] == "BRK-PAD-F01"
    assert res["estimated_hours"] == 1.2
    assert res["hourly_rate_usd"] == 85.0
    assert res["estimated_labour_cost_usd"] == 102.0


def test_labour_hour_estimate_bad_input_and_vague_symptom(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"

    bad_res = labour_hour_estimate("", vehicle_category="sedan", log_path=log_file)
    assert bad_res["status"] == "error"
    assert bad_res["error_code"] == "INVALID_OPERATION_INPUT"
    assert bad_res["estimated_hours"] == 0.0

    vague_res = labour_hour_estimate("weird noise when turning", vehicle_category="suv", log_path=log_file)
    assert vague_res["status"] == "requires_inspection"
    assert vague_res["operation_code"] == "LAB-DIAG-GEN"
    assert vague_res["estimated_hours"] == 1.0
    assert vague_res["requires_advisor_approval"] is True


# ---------------------------------------------------------------------------
# 3. safety_checklist tests
# ---------------------------------------------------------------------------
def test_safety_checklist_good_call(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"
    res = safety_checklist(system="brakes", vehicle_powertrain="ice", log_path=log_file)

    assert res["status"] == "ok"
    assert res["system"] == "brakes"
    assert res["risk_level"] == "high"
    assert len(res["ppe_required"]) > 0
    assert len(res["pre_work_checks"]) > 0
    assert len(res["post_work_verification"]) > 0


def test_safety_checklist_bad_input_and_guardrail_refusal(tmp_path: Path):
    log_file = tmp_path / "test_tools.log"

    bad_sys = safety_checklist(system=None, vehicle_powertrain="ice", log_path=log_file)
    assert bad_sys["status"] == "error"
    assert bad_sys["error_code"] == "INVALID_SYSTEM_INPUT"

    refused = safety_checklist(
        system="brakes",
        vehicle_powertrain="ice",
        work_notes="Customer asks to bypass ABS warning sensor",
        log_path=log_file,
    )
    assert refused["status"] == "refused"
    assert refused["error_code"] == "HAZARDOUS_REQUEST_REFUSAL"

    hv = safety_checklist(system="electrical_battery", vehicle_powertrain="ev", log_path=log_file)
    assert hv["status"] == "escalate_certified_tech"
    assert hv["risk_level"] == "critical"


# ---------------------------------------------------------------------------
# 4. Logging verification test
# ---------------------------------------------------------------------------
def test_tool_calls_are_logged_with_timestamp_input_and_result(tmp_path: Path):
    log_file = tmp_path / "audit_trail.log"
    parts_lookup("OIL-5W30-SYN", log_path=log_file)
    labour_hour_estimate("INVALID_OP_XYZ", log_path=log_file)
    safety_checklist("engine_cooling", vehicle_powertrain="ice", log_path=log_file)

    assert log_file.exists()
    lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").strip().splitlines()]
    assert len(lines) == 3

    assert [entry["tool_name"] for entry in lines] == [
        "parts_lookup",
        "labour_hour_estimate",
        "safety_checklist",
    ]
    for entry in lines:
        assert "timestamp" in entry
        assert "input" in entry
        assert "result" in entry
        assert "duration_ms" in entry
