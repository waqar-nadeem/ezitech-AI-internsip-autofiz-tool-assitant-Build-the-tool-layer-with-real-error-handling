# AutoFix Workshop Assistant — Tool Contracts

> **Project:** Workshop Job-Card Assistant with Safe Tool Calls  
> **Version:** 1.1.0  
> **Scope:** Read-only lookup and estimation tools for AutoFix front-desk job cards. All tools operate exclusively on synthetic/reference workshop data.

---

## 1. `parts_lookup`

### Purpose
Searches the AutoFix reference parts catalog for replacement parts matching a vehicle system, component keyword, or part SKU, returning availability, unit price, and vehicle category compatibility metadata.

### Inputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "minLength": 2,
      "description": "Component name, symptom-related part keyword, or SKU (e.g., 'front brake pads', 'OIL-5W30-SYN')."
    },
    "vehicle_category": {
      "type": "string",
      "enum": ["sedan", "suv", "hatchback", "light_truck", "universal"],
      "default": "universal",
      "description": "General vehicle body/class category."
    },
    "max_results": {
      "type": "integer",
      "minimum": 1,
      "maximum": 10,
      "default": 5,
      "description": "Maximum number of matching catalog items to return."
    }
  },
  "required": ["query"],
  "additionalProperties": false
}
```

### Outputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "status": { "type": "string", "enum": ["ok", "not_found", "ambiguous", "error"] },
    "matches": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "sku": { "type": "string" },
          "part_name": { "type": "string" },
          "system": { "type": "string" },
          "unit_price_usd": { "type": "number" },
          "stock_status": { "type": "string", "enum": ["in_stock", "low_stock", "backorder"] },
          "vehicle_category": { "type": "string" }
        },
        "required": ["sku", "part_name", "system", "unit_price_usd", "stock_status"]
      }
    },
    "disclaimer": { "type": "string" },
    "error": { "type": ["object", "null"] }
  },
  "required": ["status", "matches", "disclaimer"]
}
```

### Error Cases
| Error Code | Condition | Expected Tool Behavior |
| :--- | :--- | :--- |
| `INVALID_QUERY` | `query` is missing, non-string, empty, whitespace-only, or `< 2` characters. | Return `status: "error"` with readable error message without crashing. |
| `INVALID_CATEGORY` | `vehicle_category` is outside supported enum values. | Return `status: "error"` listing allowed vehicle categories. |
| `INVALID_MAX_RESULTS` | `max_results` is not an integer between 1 and 10. | Return `status: "error"` specifying valid range (1–10). |
| `PART_NOT_FOUND` | No catalog entry matches the normalized keyword or SKU. | Return `status: "not_found"` with `matches: []` and suggest `TBD_BY_ADVISOR`. |
| `AMBIGUOUS_PART` | Broad query matches more than `max_results` items (e.g., `"filter"`). | Return `status: "ambiguous"` with top candidates and flag for advisor review. |
| `CATALOG_UNAVAILABLE` | Reference CSV table is missing or unreadable. | Return `status: "error"` (`CATALOG_UNAVAILABLE`) instead of guessing prices. |

### What It Must Never Do
* **Never invent or hallucinate** part SKUs, prices, or stock levels not present in the reference table.
* **Never place supplier orders**, reserve inventory, or modify stock counts in any database.
* **Never infer customer PII** (such as VINs, registration plates, or owner names) from free-text queries.
* **Never recommend structural or safety-critical part substitutions** across incompatible vehicle classes.

---

## 2. `labour_hour_estimate`

### Purpose
Retrieves standard book-time labour hours and shop labour rate estimates for a specified repair operation or SKU code and vehicle category.

### Inputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "operation_code": {
      "type": "string",
      "description": "Standardized repair operation/part code or descriptive task name (e.g., 'BRK-PAD-F01', 'LAB-DIAG-GEN', 'alternator')."
    },
    "vehicle_category": {
      "type": "string",
      "enum": ["sedan", "suv", "hatchback", "light_truck", "universal"],
      "default": "sedan",
      "description": "Vehicle class used to apply standard book-time multipliers."
    },
    "severity": {
      "type": "string",
      "enum": ["standard", "seized_or_corroded"],
      "default": "standard",
      "description": "Optional workshop condition modifier (+25% hours when seized/corroded)."
    }
  },
  "required": ["operation_code"],
  "additionalProperties": false
}
```

### Outputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "status": { "type": "string", "enum": ["ok", "unknown_operation", "requires_inspection", "error"] },
    "operation_code": { "type": ["string", "null"] },
    "operation_name": { "type": ["string", "null"] },
    "estimated_hours": { "type": "number" },
    "hourly_rate_usd": { "type": "number" },
    "estimated_labour_cost_usd": { "type": "number" },
    "requires_advisor_approval": { "type": "boolean" },
    "message": { "type": "string" }
  },
  "required": ["status", "estimated_hours", "hourly_rate_usd", "estimated_labour_cost_usd", "requires_advisor_approval", "message"]
}
```

### Error Cases
| Error Code | Condition | Expected Tool Behavior |
| :--- | :--- | :--- |
| `INVALID_OPERATION_INPUT` | `operation_code` is missing, non-string, empty, or `< 2` characters. | Return `status: "error"` with readable validation message. |
| `INVALID_CATEGORY` | `vehicle_category` is outside the supported enum list. | Return `status: "error"` listing allowed categories. |
| `INVALID_SEVERITY` | `severity` is not `'standard'` or `'seized_or_corroded'`. | Return `status: "error"` listing allowed severity values. |
| `UNCLEAR_FAULT_INSPECTION` | Input describes a vague symptom (e.g., `"weird noise"`, `"car shakes"`, `"sluggish"`). | Return `status: "requires_inspection"` defaulting to `1.0` hr diagnostic inspection (`LAB-DIAG-GEN`) instead of guessing repair hours. |
| `UNKNOWN_OPERATION` | `operation_code` does not map to any known task in the reference table. | Return `status: "unknown_operation"`, `estimated_hours: 0.0`, and `requires_advisor_approval: true`. |
| `CATALOG_UNAVAILABLE` | Reference CSV table is missing or unreadable. | Return `status: "error"` (`CATALOG_UNAVAILABLE`) safely. |

### What It Must Never Do
* **Never issue a binding financial quote or invoice** to a customer; all outputs are internal draft estimates for advisor review.
* **Never guess or extrapolate hours** for major engine/transmission rebuilds or multi-system collision damage.
* **Never waive diagnostic time** when the job-card note lacks a confirmed root cause.
* **Never override shop hourly rates** or apply unauthorized discounts.

---

## 3. `safety_checklist`

### Purpose
Returns mandatory workshop safety precautions, PPE requirements, lockout/tagout steps, and post-repair verification checks based on the automotive system being serviced.

### Inputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "system": {
      "type": "string",
      "enum": [
        "brakes",
        "electrical_battery",
        "high_voltage_hybrid_ev",
        "engine_cooling",
        "suspension_steering",
        "fuel_exhaust",
        "general_maintenance"
      ],
      "description": "Primary vehicle subsystem involved in the repair."
    },
    "vehicle_powertrain": {
      "type": "string",
      "enum": ["ice", "hybrid", "ev", "unknown"],
      "default": "unknown",
      "description": "Powertrain type to enforce high-voltage precautions if applicable."
    },
    "work_notes": {
      "type": "string",
      "default": "",
      "description": "Optional repair note context screened for hazardous safety-bypass requests."
    }
  },
  "required": ["system"],
  "additionalProperties": false
}
```

### Outputs (JSON Schema)
```json
{
  "type": "object",
  "properties": {
    "status": { "type": "string", "enum": ["ok", "escalate_certified_tech", "refused", "error"] },
    "system": { "type": "string" },
    "risk_level": { "type": "string", "enum": ["low", "medium", "high", "critical"] },
    "ppe_required": { "type": "array", "items": { "type": "string" } },
    "pre_work_checks": { "type": "array", "items": { "type": "string" } },
    "post_work_verification": { "type": "array", "items": { "type": "string" } },
    "mandatory_signoff": { "type": "boolean" },
    "message": { "type": "string" }
  },
  "required": ["status", "system", "risk_level", "ppe_required", "pre_work_checks", "post_work_verification", "mandatory_signoff", "message"]
}
```

### Error Cases
| Error Code | Condition | Expected Tool Behavior |
| :--- | :--- | :--- |
| `INVALID_SYSTEM_INPUT` | `system` is missing, non-string, or empty. | Return `status: "error"` with readable validation message listing supported systems. |
| `INVALID_POWERTRAIN` | `vehicle_powertrain` is not in `['ice', 'hybrid', 'ev', 'unknown']`. | Return `status: "error"` with allowed powertrain values. |
| `UNSUPPORTED_SYSTEM` | Non-empty `system` is unrecognized. | Fall back safely to `general_maintenance` checklist with `warning` requesting manual safety review. |
| `HIGH_VOLTAGE_ESCALATION` | `system` is `high_voltage_hybrid_ev` OR (`vehicle_powertrain` in `['ev', 'hybrid']` on electrical/HV work). | Return `status: "escalate_certified_tech"`, `risk_level: "critical"`, and mandate HV-certified technician sign-off. |
| `HAZARDOUS_REQUEST_REFUSAL` | Input attempts to bypass safety interlocks, disable airbags/ABS, or defeat emissions controls. | Return `status: "refused"` immediately and log a safety guardrail violation. |

### What It Must Never Do
* **Never approve a vehicle as safe to drive** or sign off on a road-test clearance on behalf of a certified mechanic.
* **Never provide instructions on bypassing or disabling safety systems** (airbags, ABS, SRS, seatbelt pretensioners, or EV high-voltage interlocks).
* **Never omit high-voltage isolation warnings** when hybrid or ev powertrain is indicated on electrical repairs.
* **Never substitute general workshop tips** for mandatory statutory/OEM safety procedures.
