"""Run sample valid and invalid tool calls to populate logs/tool_calls.log."""
from tools.workshop_tools import parts_lookup, labour_hour_estimate, safety_checklist

if __name__ == "__main__":
    # Sample good calls
    parts_lookup("front ceramic brake pad", vehicle_category="sedan")
    parts_lookup("OIL-5W30-SYN", vehicle_category="universal")
    labour_hour_estimate("BRK-PAD-F01", vehicle_category="sedan", severity="standard")
    labour_hour_estimate("ALT-120A-01", vehicle_category="suv", severity="seized_or_corroded")
    safety_checklist("brakes", vehicle_powertrain="ice")
    safety_checklist("electrical_battery", vehicle_powertrain="ev")

    # Sample bad / edge-case calls (handled gracefully without crashing)
    parts_lookup("", vehicle_category="sedan")
    parts_lookup("filter", vehicle_category="universal", max_results=2)
    labour_hour_estimate("weird noise when turning", vehicle_category="sedan")
    labour_hour_estimate("UNKNOWN-999", vehicle_category="sedan")
    safety_checklist("", vehicle_powertrain="ice")
    safety_checklist("brakes", vehicle_powertrain="ice", work_notes="bypass ABS sensor")
    print("Sample tool calls executed and logged to logs/tool_calls.log")
