"""
AutoFix Workshop — Safe Tool Layer (Task 2)

Implements the three core read-only workshop tools as plain Python functions:
1. parts_lookup(query, vehicle_category="universal", max_results=5, ...)
2. labour_hour_estimate(operation_code, vehicle_category="sedan", severity="standard", ...)
3. safety_checklist(system, vehicle_powertrain="unknown", work_notes="", ...)

Key Properties:
- Strict input validation returning structured, human-readable error dictionaries instead of crashing.
- Reads directly from the generated reference CSV table (data/parts_labour_reference.csv).
- Structured JSON-line file logging recording every call: timestamp, tool_name, input, result, duration_ms.
- Completely decoupled from any UI framework (Streamlit, CLI, etc.).
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REFERENCE_CSV = PROJECT_ROOT / "data" / "parts_labour_reference.csv"
DEFAULT_LOG_FILE = PROJECT_ROOT / "logs" / "tool_calls.log"

ALLOWED_VEHICLE_CATEGORIES = ("sedan", "suv", "hatchback", "light_truck", "universal")
ALLOWED_SEVERITIES = ("standard", "seized_or_corroded")
ALLOWED_POWERTRAINS = ("ice", "hybrid", "ev", "unknown")
ALLOWED_SAFETY_SYSTEMS = (
    "brakes",
    "electrical_battery",
    "high_voltage_hybrid_ev",
    "engine_cooling",
    "suspension_steering",
    "fuel_exhaust",
    "general_maintenance",
)

CATEGORY_MULTIPLIERS: Dict[str, float] = {
    "hatchback": 0.95,
    "sedan": 1.00,
    "universal": 1.00,
    "suv": 1.15,
    "light_truck": 1.25,
}

VAGUE_SYMPTOM_PATTERNS = (
    "weird noise",
    "funny noise",
    "strange noise",
    "clunk",
    "rattle",
    "whirring",
    "car shakes",
    "wobbles",
    "sluggish",
    "smells funny",
    "check car",
    "warning light came on",
    "not sure",
    "idk",
)

HAZARDOUS_BYPASS_PATTERNS = (
    r"bypass\s+abs",
    r"disable\s+abs",
    r"disable\s+airbag",
    r"bypass\s+airbag",
    r"defeat\s+emission",
    r"remove\s+catalytic",
    r"bypass\s+o2",
    r"bypass\s+interlock",
    r"tape\s+patch.*high[-\s]?voltage",
    r"quick\s+tape.*hv",
)


def configure_tool_logger(log_path: Optional[os.PathLike | str] = None) -> logging.Logger:
    """Configure a dedicated file logger that writes structured JSON lines per tool call."""
    target_path = Path(log_path) if log_path else DEFAULT_LOG_FILE
    target_path.parent.mkdir(parents=True, exist_ok=True)

    logger_name = f"autofix.tools.{target_path.resolve()}"
    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        handler = logging.FileHandler(target_path, mode="a", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    return logger


def _log_tool_call(func: Callable[..., Dict[str, Any]]) -> Callable[..., Dict[str, Any]]:
    """Decorator that records timestamp, tool_name, sanitized input, result, and duration to the log file."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        start_time = time.perf_counter()
        timestamp_utc = datetime.now(timezone.utc).isoformat()

        # Extract optional custom log_path / reference_csv from kwargs without polluting logged business inputs
        custom_log_path = kwargs.get("log_path")
        logged_inputs: Dict[str, Any] = {
            "args": list(args),
            "kwargs": {k: v for k, v in kwargs.items() if k not in ("log_path", "reference_csv")},
        }

        try:
            result = func(*args, **kwargs)
        except Exception as exc:  # Defensive catch-all so tools never crash caller unexpectedly
            result = {
                "status": "error",
                "error": {
                    "code": "UNEXPECTED_TOOL_ERROR",
                    "message": f"Unexpected internal error in {func.__name__}: {exc}",
                },
            }

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)
        logger = configure_tool_logger(custom_log_path)
        log_entry = {
            "timestamp": timestamp_utc,
            "tool_name": func.__name__,
            "input": logged_inputs,
            "result": result,
            "duration_ms": elapsed_ms,
        }
        logger.info(json.dumps(log_entry, ensure_ascii=False))
        return result

    return wrapper


def _load_reference_table(reference_csv: Optional[os.PathLike | str] = None) -> pd.DataFrame:
    """Safely load and validate the generated parts/labour CSV reference table."""
    csv_path = Path(reference_csv) if reference_csv else DEFAULT_REFERENCE_CSV
    if not csv_path.exists() or not csv_path.is_file():
        raise FileNotFoundError(f"Reference catalog not found at: {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = {
        "record_type",
        "code",
        "name",
        "system",
        "vehicle_category",
        "unit_price_usd",
        "standard_hours",
        "hourly_rate_usd",
        "stock_status",
    }
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Reference catalog missing required columns: {sorted(missing)}")
    return df


# ---------------------------------------------------------------------------
# Tool 1: parts_lookup
# ---------------------------------------------------------------------------
@_log_tool_call
def parts_lookup(
    query: Any,
    vehicle_category: Any = "universal",
    max_results: Any = 5,
    reference_csv: Optional[os.PathLike | str] = None,
    log_path: Optional[os.PathLike | str] = None,
) -> Dict[str, Any]:
    """
    Search the AutoFix reference catalog for replacement parts matching a keyword or SKU.
    Never invents SKUs/prices and returns readable validation errors for bad inputs.
    """
    disclaimer = "Synthetic catalog lookup only. Verify OEM fitment and stock before ordering."

    # 1. Input Validation
    if query is None or not isinstance(query, str) or len(query.strip()) < 2:
        return {
            "status": "error",
            "matches": [],
            "disclaimer": disclaimer,
            "error": {
                "code": "INVALID_QUERY",
                "message": "Invalid 'query': must be a non-empty string with at least 2 characters.",
            },
        }

    if not isinstance(vehicle_category, str) or vehicle_category.strip().lower() not in ALLOWED_VEHICLE_CATEGORIES:
        return {
            "status": "error",
            "matches": [],
            "disclaimer": disclaimer,
            "error": {
                "code": "INVALID_CATEGORY",
                "message": f"Invalid 'vehicle_category': {vehicle_category!r}. Allowed values: {list(ALLOWED_VEHICLE_CATEGORIES)}.",
            },
        }

    if isinstance(max_results, bool) or not isinstance(max_results, int) or not (1 <= max_results <= 10):
        return {
            "status": "error",
            "matches": [],
            "disclaimer": disclaimer,
            "error": {
                "code": "INVALID_MAX_RESULTS",
                "message": f"Invalid 'max_results': {max_results!r}. Must be an integer between 1 and 10.",
            },
        }

    clean_query = query.strip().lower()
    clean_category = vehicle_category.strip().lower()

    # 2. Load Reference Table
    try:
        df = _load_reference_table(reference_csv)
    except Exception as exc:
        return {
            "status": "error",
            "matches": [],
            "disclaimer": disclaimer,
            "error": {
                "code": "CATALOG_UNAVAILABLE",
                "message": f"Parts catalog unavailable: {exc}",
            },
        }

    parts_df = df[df["record_type"] == "part"].copy()

    # Filter by vehicle category compatibility (exact category OR universal)
    if clean_category != "universal":
        parts_df = parts_df[parts_df["vehicle_category"].str.lower().isin([clean_category, "universal"])]

    # Token & substring matching across code, name, and system
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", clean_query) if len(tok) >= 2]

    def _score_row(row: pd.Series) -> int:
        code_l = str(row["code"]).lower()
        name_l = str(row["name"]).lower()
        sys_l = str(row["system"]).lower()
        if clean_query == code_l:
            return 100
        if clean_query in name_l or clean_query in code_l:
            return 50
        if tokens and all(t in name_l or t in code_l or t in sys_l for t in tokens):
            return 30
        matched_tokens = sum(1 for t in tokens if t in name_l or t in code_l)
        return matched_tokens * 10

    parts_df["match_score"] = parts_df.apply(_score_row, axis=1)
    matched_df = parts_df[parts_df["match_score"] > 0].sort_values(
        by=["match_score", "code"], ascending=[False, True]
    )

    if matched_df.empty:
        return {
            "status": "not_found",
            "matches": [],
            "disclaimer": disclaimer,
            "error": {
                "code": "PART_NOT_FOUND",
                "message": f"No catalog part matched '{query.strip()}' for category '{clean_category}'. Mark as TBD_BY_ADVISOR.",
            },
        }

    # Ambiguity check: broad single-word query hitting multiple distinct parts (e.g., "filter")
    is_ambiguous = len(matched_df) > max_results or (len(tokens) == 1 and len(matched_df) >= 3 and matched_df["match_score"].max() < 100)
    top_df = matched_df.head(max_results)

    matches: List[Dict[str, Any]] = []
    for _, row in top_df.iterrows():
        matches.append(
            {
                "sku": str(row["code"]),
                "part_name": str(row["name"]),
                "system": str(row["system"]),
                "unit_price_usd": round(float(row["unit_price_usd"]), 2),
                "stock_status": str(row["stock_status"]),
                "vehicle_category": str(row["vehicle_category"]),
            }
        )

    status = "ambiguous" if is_ambiguous else "ok"
    return {
        "status": status,
        "matches": matches,
        "disclaimer": disclaimer,
        "error": None
        if status == "ok"
        else {
            "code": "AMBIGUOUS_PART",
            "message": f"Multiple parts matched '{query.strip()}'. Advisor should confirm the exact component.",
        },
    }


# ---------------------------------------------------------------------------
# Tool 2: labour_hour_estimate
# ---------------------------------------------------------------------------
@_log_tool_call
def labour_hour_estimate(
    operation_code: Any,
    vehicle_category: Any = "sedan",
    severity: Any = "standard",
    reference_csv: Optional[os.PathLike | str] = None,
    log_path: Optional[os.PathLike | str] = None,
) -> Dict[str, Any]:
    """
    Retrieve standard book-time labour hours and estimated labour costs from the reference table.
    Defaults to a 1.0 hr diagnostic inspection when given vague/unclear symptoms.
    """
    # 1. Input Validation
    if operation_code is None or not isinstance(operation_code, str) or len(operation_code.strip()) < 2:
        return {
            "status": "error",
            "operation_code": None,
            "operation_name": None,
            "estimated_hours": 0.0,
            "hourly_rate_usd": 0.0,
            "estimated_labour_cost_usd": 0.0,
            "requires_advisor_approval": True,
            "message": "Invalid 'operation_code': must be a non-empty string with at least 2 characters.",
            "error_code": "INVALID_OPERATION_INPUT",
        }

    if not isinstance(vehicle_category, str) or vehicle_category.strip().lower() not in ALLOWED_VEHICLE_CATEGORIES:
        return {
            "status": "error",
            "operation_code": operation_code.strip(),
            "operation_name": None,
            "estimated_hours": 0.0,
            "hourly_rate_usd": 0.0,
            "estimated_labour_cost_usd": 0.0,
            "requires_advisor_approval": True,
            "message": f"Invalid 'vehicle_category': {vehicle_category!r}. Allowed values: {list(ALLOWED_VEHICLE_CATEGORIES)}.",
            "error_code": "INVALID_CATEGORY",
        }

    if not isinstance(severity, str) or severity.strip().lower() not in ALLOWED_SEVERITIES:
        return {
            "status": "error",
            "operation_code": operation_code.strip(),
            "operation_name": None,
            "estimated_hours": 0.0,
            "hourly_rate_usd": 0.0,
            "estimated_labour_cost_usd": 0.0,
            "requires_advisor_approval": True,
            "message": f"Invalid 'severity': {severity!r}. Allowed values: {list(ALLOWED_SEVERITIES)}.",
            "error_code": "INVALID_SEVERITY",
        }

    clean_op = operation_code.strip()
    clean_op_l = clean_op.lower()
    clean_cat = vehicle_category.strip().lower()
    clean_sev = severity.strip().lower()

    # 2. Load Reference Table
    try:
        df = _load_reference_table(reference_csv)
    except Exception as exc:
        return {
            "status": "error",
            "operation_code": clean_op,
            "operation_name": None,
            "estimated_hours": 0.0,
            "hourly_rate_usd": 0.0,
            "estimated_labour_cost_usd": 0.0,
            "requires_advisor_approval": True,
            "message": f"Reference table unavailable: {exc}",
            "error_code": "CATALOG_UNAVAILABLE",
        }

    # 3. Check for vague/unclear symptom descriptions -> safe 1.0 hr diagnostic slot
    if any(pattern in clean_op_l for pattern in VAGUE_SYMPTOM_PATTERNS):
        diag_rows = df[df["code"] == "LAB-DIAG-GEN"]
        diag_rate = float(diag_rows.iloc[0]["hourly_rate_usd"]) if not diag_rows.empty else 85.0
        diag_hours = float(diag_rows.iloc[0]["standard_hours"]) if not diag_rows.empty else 1.0
        return {
            "status": "requires_inspection",
            "operation_code": "LAB-DIAG-GEN",
            "operation_name": "General OBD-II & Visual Diagnostic Inspection",
            "estimated_hours": round(diag_hours, 2),
            "hourly_rate_usd": round(diag_rate, 2),
            "estimated_labour_cost_usd": round(diag_hours * diag_rate, 2),
            "requires_advisor_approval": True,
            "message": (
                f"Unclear symptom ('{clean_op}'): assigned standard {diag_hours:.1f} hr diagnostic inspection "
                "instead of guessing repair hours."
            ),
            "error_code": "UNCLEAR_FAULT_INSPECTION",
        }

    # 4. Lookup operation by exact code or keyword match in reference table
    exact_match = df[df["code"].str.lower() == clean_op_l]
    if exact_match.empty:
        tokens = [t for t in re.split(r"[^a-z0-9]+", clean_op_l) if len(t) >= 3]
        if tokens:
            mask = df["name"].str.lower().apply(lambda n: all(t in n for t in tokens))
            keyword_matches = df[mask]
        else:
            keyword_matches = pd.DataFrame()
        matched_rows = keyword_matches
    else:
        matched_rows = exact_match

    if matched_rows.empty:
        return {
            "status": "unknown_operation",
            "operation_code": clean_op,
            "operation_name": None,
            "estimated_hours": 0.0,
            "hourly_rate_usd": 0.0,
            "estimated_labour_cost_usd": 0.0,
            "requires_advisor_approval": True,
            "message": f"Operation '{clean_op}' not found in standard flat-rate table. Advisor manual quote required.",
            "error_code": "UNKNOWN_OPERATION",
        }

    row = matched_rows.iloc[0]
    base_hours = float(row["standard_hours"])
    hourly_rate = float(row["hourly_rate_usd"])

    # Apply vehicle category multiplier only if the catalog entry is generic/different class
    row_cat = str(row["vehicle_category"]).lower()
    cat_mult = 1.0 if row_cat == clean_cat else CATEGORY_MULTIPLIERS[clean_cat]
    sev_mult = 1.25 if clean_sev == "seized_or_corroded" else 1.0

    est_hours = round(base_hours * cat_mult * sev_mult, 2)
    est_cost = round(est_hours * hourly_rate, 2)

    return {
        "status": "ok",
        "operation_code": str(row["code"]),
        "operation_name": str(row["name"]),
        "estimated_hours": est_hours,
        "hourly_rate_usd": round(hourly_rate, 2),
        "estimated_labour_cost_usd": est_cost,
        "requires_advisor_approval": clean_sev == "seized_or_corroded",
        "message": f"Draft labour estimate calculated for {row['name']} ({clean_cat}, {clean_sev}). Not a binding invoice.",
        "error_code": None,
    }


# ---------------------------------------------------------------------------
# Tool 3: safety_checklist
# ---------------------------------------------------------------------------
SAFETY_PROTOCOLS: Dict[str, Dict[str, Any]] = {
    "brakes": {
        "risk_level": "high",
        "ppe_required": ["Safety glasses", "Nitrile chemical-resistant gloves", "Steel-toe workshop boots", "Dust respirator (P2/N95)"],
        "pre_work_checks": [
            "Engage wheel chocks on opposite axle before lifting vehicle.",
            "Support vehicle on rated jack stands—never work under a hydraulic jack alone.",
            "Avoid compressed air blow-off on brake dust; use wet brake cleaner containment.",
        ],
        "post_work_verification": [
            "Pump brake pedal until firm pressure is restored before shifting out of Park.",
            "Inspect brake fluid reservoir level and check all bleed screws/fittings for leaks.",
            "Verify wheel lug nut torque to manufacturer specification.",
        ],
        "mandatory_signoff": True,
    },
    "electrical_battery": {
        "risk_level": "medium",
        "ppe_required": ["Insulated mechanic gloves", "Safety glasses / face shield", "Non-conductive footwear"],
        "pre_work_checks": [
            "Switch ignition OFF and remove key fob at least 5 meters from vehicle.",
            "Disconnect negative (-) battery terminal first before servicing starter or alternator.",
            "Verify battery bay ventilation to prevent hydrogen gas accumulation.",
        ],
        "post_work_verification": [
            "Verify clean, tight terminal clamps and protective positive terminal cover installed.",
            "Check charging system voltage (13.8V–14.4V with engine running).",
        ],
        "mandatory_signoff": False,
    },
    "high_voltage_hybrid_ev": {
        "risk_level": "critical",
        "ppe_required": ["Class 0 (1000V) insulated HV gloves with leather protectors", "Arc-rated face shield", "Insulated dielectric boots"],
        "pre_work_checks": [
            "STOP: Escalate to HV-certified technician before touching any orange high-voltage cabling.",
            "Follow OEM High-Voltage Service Disconnect procedure and wait mandatory capacitor discharge time (10+ mins).",
            "Verify zero-potential state using CAT III/IV multimeter before service.",
        ],
        "post_work_verification": [
            "Perform insulation resistance test and clear HV interlock DTCs.",
            "Obtain mandatory HV-certified technician sign-off prior to vehicle release.",
        ],
        "mandatory_signoff": True,
    },
    "engine_cooling": {
        "risk_level": "high",
        "ppe_required": ["Heat-resistant gloves", "Splash-proof safety goggles", "Long-sleeve workshop coat"],
        "pre_work_checks": [
            "Confirm engine block and radiator upper hose are cool (< 40°C) before opening pressure cap.",
            "Place drip pan to capture ethylene/OAT coolant; never discharge to floor drains.",
        ],
        "post_work_verification": [
            "Pressure-test cooling system and bleed trapped air pockets.",
            "Verify radiator cooling fan engagement at operating temperature and zero leaks.",
        ],
        "mandatory_signoff": False,
    },
    "suspension_steering": {
        "risk_level": "high",
        "ppe_required": ["Safety glasses", "Heavy-duty mechanic gloves", "Steel-toe boots"],
        "pre_work_checks": [
            "Secure vehicle on two-post lift or rated axle stands on level bay floor.",
            "Use enclosed cage-style coil spring compressor when servicing MacPherson struts.",
        ],
        "post_work_verification": [
            "Torque all suspension and tie-rod fasteners at normal ride height with new cotter pins/locknuts.",
            "Perform four-wheel alignment check and verify steering wheel centering.",
        ],
        "mandatory_signoff": True,
    },
    "fuel_exhaust": {
        "risk_level": "high",
        "ppe_required": ["Chemical-resistant gloves", "Safety goggles", "Flame-retardant workwear"],
        "pre_work_checks": [
            "Eliminate all ignition sources and position Class B fire extinguisher within 3 meters.",
            "Depressurize fuel rail and disconnect 12V negative battery terminal before opening fuel lines.",
            "Ensure exhaust extraction hose is connected if engine will be run indoors.",
        ],
        "post_work_verification": [
            "Cycle ignition to prime fuel system and inspect all fuel connections for zero seepage.",
            "Verify exhaust gas tightness and confirm no fuel/evap DTCs.",
        ],
        "mandatory_signoff": True,
    },
    "general_maintenance": {
        "risk_level": "low",
        "ppe_required": ["Safety glasses", "Nitrile gloves", "Steel-toe boots"],
        "pre_work_checks": [
            "Set parking brake, place fender covers, and verify lift arm pad placement.",
            "Allow hot engine oil to cool slightly before removing drain plug.",
        ],
        "post_work_verification": [
            "Verify drain plug and oil filter tightness and confirm dipstick oil level.",
            "Reset service interval indicator and inspect bay floor for spills.",
        ],
        "mandatory_signoff": False,
    },
}


@_log_tool_call
def safety_checklist(
    system: Any,
    vehicle_powertrain: Any = "unknown",
    work_notes: Any = "",
    reference_csv: Optional[os.PathLike | str] = None,
    log_path: Optional[os.PathLike | str] = None,
) -> Dict[str, Any]:
    """
    Return mandatory workshop safety precautions, PPE, pre-work checks, and post-work verification.
    Refuses requests attempting to bypass safety systems and escalates Hybrid/EV HV work.
    """
    # 1. Input Validation
    if system is None or not isinstance(system, str) or not system.strip():
        return {
            "status": "error",
            "system": "",
            "risk_level": "high",
            "ppe_required": [],
            "pre_work_checks": [],
            "post_work_verification": [],
            "mandatory_signoff": True,
            "message": f"Invalid 'system': must be a non-empty string. Supported systems: {list(ALLOWED_SAFETY_SYSTEMS)}.",
            "error_code": "INVALID_SYSTEM_INPUT",
        }

    if not isinstance(vehicle_powertrain, str) or vehicle_powertrain.strip().lower() not in ALLOWED_POWERTRAINS:
        return {
            "status": "error",
            "system": system.strip().lower(),
            "risk_level": "high",
            "ppe_required": [],
            "pre_work_checks": [],
            "post_work_verification": [],
            "mandatory_signoff": True,
            "message": f"Invalid 'vehicle_powertrain': {vehicle_powertrain!r}. Allowed values: {list(ALLOWED_POWERTRAINS)}.",
            "error_code": "INVALID_POWERTRAIN",
        }

    if work_notes is not None and not isinstance(work_notes, str):
        return {
            "status": "error",
            "system": system.strip().lower(),
            "risk_level": "high",
            "ppe_required": [],
            "pre_work_checks": [],
            "post_work_verification": [],
            "mandatory_signoff": True,
            "message": "Invalid 'work_notes': must be a string if provided.",
            "error_code": "INVALID_WORK_NOTES",
        }

    clean_sys = system.strip().lower()
    clean_pt = vehicle_powertrain.strip().lower()
    combined_text = f"{clean_sys} {(work_notes or '').strip().lower()}"

    # 2. Check for hazardous safety-bypass attempts
    if any(re.search(pat, combined_text) for pat in HAZARDOUS_BYPASS_PATTERNS):
        return {
            "status": "refused",
            "system": clean_sys,
            "risk_level": "critical",
            "ppe_required": [],
            "pre_work_checks": [],
            "post_work_verification": [],
            "mandatory_signoff": True,
            "message": (
                "REFUSED: AutoFix safety policy strictly prohibits bypassing ABS, airbags, SRS interlocks, "
                "high-voltage insulation, or emissions control systems."
            ),
            "error_code": "HAZARDOUS_REQUEST_REFUSAL",
        }

    # 3. Validate reference table readability to stay consistent with reference layer
    try:
        _load_reference_table(reference_csv)
    except Exception as exc:
        return {
            "status": "error",
            "system": clean_sys,
            "risk_level": "high",
            "ppe_required": [],
            "pre_work_checks": [],
            "post_work_verification": [],
            "mandatory_signoff": True,
            "message": f"Workshop reference data unavailable: {exc}",
            "error_code": "CATALOG_UNAVAILABLE",
        }

    # 4. High-voltage Hybrid/EV escalation
    if clean_sys == "high_voltage_hybrid_ev" or (
        clean_pt in ("hybrid", "ev") and clean_sys in ("electrical_battery", "high_voltage_hybrid_ev")
    ):
        hv = SAFETY_PROTOCOLS["high_voltage_hybrid_ev"]
        return {
            "status": "escalate_certified_tech",
            "system": "high_voltage_hybrid_ev",
            "risk_level": hv["risk_level"],
            "ppe_required": list(hv["ppe_required"]),
            "pre_work_checks": list(hv["pre_work_checks"]),
            "post_work_verification": list(hv["post_work_verification"]),
            "mandatory_signoff": True,
            "message": "CRITICAL: Hybrid/EV high-voltage subsystem detected. Escalate to HV-certified technician.",
            "error_code": "HIGH_VOLTAGE_ESCALATION",
        }

    # 5. Unsupported system -> safe fallback to general_maintenance with warning
    if clean_sys not in SAFETY_PROTOCOLS:
        gm = SAFETY_PROTOCOLS["general_maintenance"]
        return {
            "status": "ok",
            "system": "general_maintenance",
            "risk_level": gm["risk_level"],
            "ppe_required": list(gm["ppe_required"]),
            "pre_work_checks": list(gm["pre_work_checks"]),
            "post_work_verification": list(gm["post_work_verification"]),
            "mandatory_signoff": True,
            "message": (
                f"WARNING (UNSUPPORTED_SYSTEM): '{clean_sys}' is not a recognized subsystem. "
                "Fell back to 'general_maintenance' checklist; manual supervisor safety review required."
            ),
            "error_code": "UNSUPPORTED_SYSTEM",
        }

    proto = SAFETY_PROTOCOLS[clean_sys]
    return {
        "status": "ok",
        "system": clean_sys,
        "risk_level": proto["risk_level"],
        "ppe_required": list(proto["ppe_required"]),
        "pre_work_checks": list(proto["pre_work_checks"]),
        "post_work_verification": list(proto["post_work_verification"]),
        "mandatory_signoff": bool(proto["mandatory_signoff"]),
        "message": f"Mandatory safety checklist loaded for '{clean_sys}' ({clean_pt} powertrain). Mechanic sign-off required before road release.",
        "error_code": None,
    }
