"""
AutoFix Workshop — Synthetic Sample Data Generator

Generates:
1. data/parts_labour_reference.csv  (Parts catalog & standard labour operations)
2. data/job_card_notes.csv          (40 realistic synthetic job-card notes, including messy/incomplete cases)
3. data/job_card_notes.json         (JSON twin of the generated job-card notes with metadata)

Notice:
- 100% synthetic data marked with is_synthetic=True and SYNTH-* identifiers.
- Contains zero real customer names, phone numbers, VINs, or vehicle registration plates.
"""

import os
import json
import random
import pandas as pd

try:
    from faker import Faker
    fake = Faker()
    Faker.seed(2026)
except ImportError:
    fake = None

SEED = 2026
random.seed(SEED)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(DATA_DIR, exist_ok=True)


def build_parts_labour_reference() -> pd.DataFrame:
    """Create the synthetic AutoFix parts and standard labour reference table."""
    records = [
        # Brakes
        {"record_type": "part", "code": "BRK-PAD-F01", "name": "Front Ceramic Brake Pad Set", "system": "brakes", "vehicle_category": "sedan", "unit_price_usd": 58.00, "standard_hours": 1.2, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "BRK-PAD-F02", "name": "Front Heavy-Duty Brake Pad Set", "system": "brakes", "vehicle_category": "suv", "unit_price_usd": 74.50, "standard_hours": 1.5, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "BRK-PAD-R01", "name": "Rear Brake Pad Set", "system": "brakes", "vehicle_category": "universal", "unit_price_usd": 49.00, "standard_hours": 1.1, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "BRK-ROT-F01", "name": "Front Vented Brake Rotor (Pair)", "system": "brakes", "vehicle_category": "sedan", "unit_price_usd": 112.00, "standard_hours": 1.6, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "BRK-FLD-DOT4", "name": "DOT 4 Synthetic Brake Fluid (1L)", "system": "brakes", "vehicle_category": "universal", "unit_price_usd": 14.50, "standard_hours": 0.6, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        # General Maintenance / Filters / Oil
        {"record_type": "part", "code": "OIL-5W30-SYN", "name": "Full Synthetic Engine Oil 5W-30 (5L)", "system": "general_maintenance", "vehicle_category": "universal", "unit_price_usd": 42.00, "standard_hours": 0.5, "hourly_rate_usd": 80.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "FLT-OIL-101", "name": "Spin-On Engine Oil Filter", "system": "general_maintenance", "vehicle_category": "universal", "unit_price_usd": 12.00, "standard_hours": 0.5, "hourly_rate_usd": 80.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "FLT-AIR-202", "name": "Engine Intake Air Filter", "system": "general_maintenance", "vehicle_category": "sedan", "unit_price_usd": 19.50, "standard_hours": 0.3, "hourly_rate_usd": 80.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "FLT-CAB-303", "name": "Activated Carbon Cabin Air Filter", "system": "general_maintenance", "vehicle_category": "universal", "unit_price_usd": 22.00, "standard_hours": 0.3, "hourly_rate_usd": 80.00, "stock_status": "low_stock", "is_synthetic": True},
        {"record_type": "part", "code": "SPK-IRID-04", "name": "Iridium Spark Plug (Set of 4)", "system": "general_maintenance", "vehicle_category": "hatchback", "unit_price_usd": 46.00, "standard_hours": 1.0, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        # Electrical & Battery
        {"record_type": "part", "code": "BAT-12V-60AH", "name": "12V 60Ah Maintenance-Free AGM Battery", "system": "electrical_battery", "vehicle_category": "sedan", "unit_price_usd": 135.00, "standard_hours": 0.5, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "ALT-120A-01", "name": "Remanufactured 120A Alternator", "system": "electrical_battery", "vehicle_category": "sedan", "unit_price_usd": 215.00, "standard_hours": 1.8, "hourly_rate_usd": 90.00, "stock_status": "low_stock", "is_synthetic": True},
        {"record_type": "part", "code": "STR-MTR-09", "name": "12V Starter Motor Assembly", "system": "electrical_battery", "vehicle_category": "suv", "unit_price_usd": 185.00, "standard_hours": 1.7, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        # Engine Cooling
        {"record_type": "part", "code": "RAD-ALU-401", "name": "Aluminum Core Radiator", "system": "engine_cooling", "vehicle_category": "sedan", "unit_price_usd": 178.00, "standard_hours": 2.4, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "THM-HSG-112", "name": "Thermostat & Gasket Assembly", "system": "engine_cooling", "vehicle_category": "universal", "unit_price_usd": 34.00, "standard_hours": 1.3, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "WTR-PMP-210", "name": "Engine Water Pump Kit", "system": "engine_cooling", "vehicle_category": "suv", "unit_price_usd": 96.00, "standard_hours": 2.8, "hourly_rate_usd": 90.00, "stock_status": "backorder", "is_synthetic": True},
        {"record_type": "part", "code": "CLT-OAT-5L", "name": "Premixed OAT Engine Coolant (5L)", "system": "engine_cooling", "vehicle_category": "universal", "unit_price_usd": 21.00, "standard_hours": 0.7, "hourly_rate_usd": 85.00, "stock_status": "in_stock", "is_synthetic": True},
        # Suspension & Steering
        {"record_type": "part", "code": "SUS-STR-F01", "name": "Front Strut & Coil Assembly (Single)", "system": "suspension_steering", "vehicle_category": "sedan", "unit_price_usd": 142.00, "standard_hours": 1.8, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "SUS-TIE-08", "name": "Outer Tie Rod End", "system": "suspension_steering", "vehicle_category": "universal", "unit_price_usd": 31.00, "standard_hours": 0.9, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "SUS-WBH-15", "name": "Front Wheel Hub & Bearing Unit", "system": "suspension_steering", "vehicle_category": "suv", "unit_price_usd": 118.00, "standard_hours": 1.6, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        # Fuel & Exhaust
        {"record_type": "part", "code": "EXH-O2S-01", "name": "Upstream Heated Oxygen (O2) Sensor", "system": "fuel_exhaust", "vehicle_category": "universal", "unit_price_usd": 68.00, "standard_hours": 0.8, "hourly_rate_usd": 90.00, "stock_status": "in_stock", "is_synthetic": True},
        {"record_type": "part", "code": "FUL-PMP-77", "name": "In-Tank Electric Fuel Pump Module", "system": "fuel_exhaust", "vehicle_category": "sedan", "unit_price_usd": 165.00, "standard_hours": 2.1, "hourly_rate_usd": 95.00, "stock_status": "low_stock", "is_synthetic": True},
        # Standalone Labour Operations
        {"record_type": "labour_op", "code": "LAB-DIAG-GEN", "name": "General OBD-II & Visual Diagnostic Inspection", "system": "general_maintenance", "vehicle_category": "universal", "unit_price_usd": 0.00, "standard_hours": 1.0, "hourly_rate_usd": 85.00, "stock_status": "n/a", "is_synthetic": True},
        {"record_type": "labour_op", "code": "LAB-ALGN-4W", "name": "Four-Wheel Laser Alignment", "system": "suspension_steering", "vehicle_category": "universal", "unit_price_usd": 0.00, "standard_hours": 1.0, "hourly_rate_usd": 85.00, "stock_status": "n/a", "is_synthetic": True},
        {"record_type": "labour_op", "code": "LAB-HV-ISO", "name": "Hybrid/EV High-Voltage De-energize & Isolation Check", "system": "high_voltage_hybrid_ev", "vehicle_category": "universal", "unit_price_usd": 0.00, "standard_hours": 0.8, "hourly_rate_usd": 110.00, "stock_status": "n/a", "is_synthetic": True},
    ]
    return pd.DataFrame(records)


def build_job_card_notes() -> pd.DataFrame:
    """Generate 40 synthetic AutoFix front-desk job-card notes."""
    vehicle_tags = [
        ("sedan", "ice", "Compact Sedan (Synthetic Fleet #A1)"),
        ("suv", "ice", "Midsize SUV (Synthetic Fleet #B2)"),
        ("hatchback", "ice", "5-Door Hatchback (Synthetic Fleet #C3)"),
        ("light_truck", "ice", "Pickup Utility (Synthetic Fleet #D4)"),
        ("sedan", "hybrid", "Hybrid Sedan (Synthetic Fleet #E5)"),
        ("suv", "ev", "Electric Crossover (Synthetic Fleet #F6)"),
    ]

    clear_templates = [
        ("brakes", "Front brake pads squealing loudly under light braking; replace front ceramic pads and inspect rotors."),
        ("brakes", "Pulsation in brake pedal at highway speed. Customer requests front rotors and brake pad set replacement."),
        ("brakes", "Spongy brake pedal feel after routine check; perform DOT 4 brake fluid flush and bleed all four corners."),
        ("brakes", "Rear brake pads worn down to 2mm wear indicator; fit new rear brake pad set."),
        ("general_maintenance", "Due for 10,000 km periodic service: drain oil, replace 5W-30 synthetic oil and spin-on oil filter."),
        ("general_maintenance", "Engine idling rough at cold start; replace set of 4 iridium spark plugs and check intake air filter."),
        ("general_maintenance", "Musty smell from AC vents; replace activated carbon cabin air filter and engine intake air filter."),
        ("general_maintenance", "Standard oil change requested before road trip; use 5W-30 full synthetic oil and new oil filter."),
        ("electrical_battery", "Car struggled to crank this morning; battery load test failed. Install new 12V 60Ah AGM battery."),
        ("electrical_battery", "Battery warning light illuminated on dash, alternator output at 12.1V; replace 120A alternator."),
        ("electrical_battery", "Single click when turning key, battery tests healthy at 12.6V; replace starter motor assembly."),
        ("engine_cooling", "Temperature gauge climbing in traffic; thermostat stuck closed. Replace thermostat and top up OAT coolant."),
        ("engine_cooling", "Visible coolant drip from radiator lower seam; install new aluminum core radiator and refill coolant."),
        ("engine_cooling", "Coolant weep hole leaking near timing cover; quote water pump kit replacement and OAT coolant."),
        ("suspension_steering", "Clunking noise over speed bumps on front left; replace front strut and coil assembly and run alignment."),
        ("suspension_steering", "Play in steering wheel and uneven inner tire wear; replace outer tie rod end and perform 4-wheel alignment."),
        ("suspension_steering", "Humming growl from front right wheel that increases with speed; replace front wheel hub & bearing unit."),
        ("fuel_exhaust", "Check engine light on with P0135 heater circuit code; replace upstream heated oxygen (O2) sensor."),
        ("fuel_exhaust", "Engine cranks but no fuel pressure at rail; replace in-tank electric fuel pump module."),
        ("brakes", "SUV front brakes grinding on metal; urgent front heavy-duty brake pad set and rotor check."),
        ("general_maintenance", "Full minor service: 5W-30 synthetic oil, oil filter, engine air filter, and cabin filter."),
        ("electrical_battery", "Intermittent no-start on SUV; bench test confirmed failing starter motor, fit replacement starter."),
        ("engine_cooling", "Overheating warning on highway; pressure test shows leaking radiator tank, replace radiator and flush."),
        ("suspension_steering", "Vehicle pulling right after hitting pothole; inspect tie rod end and complete four-wheel laser alignment."),
        ("brakes", "Annual brake service: replace rear brake pads and flush DOT 4 brake fluid."),
        ("fuel_exhaust", "Poor fuel economy and sluggish throttle; diagnostic points to lazy upstream O2 sensor, replace sensor."),
        ("general_maintenance", "40,000 km tune-up: replace 4 iridium spark plugs and engine intake air filter."),
        ("electrical_battery", "Dim headlights at idle and low charging voltage; replace 120A alternator and test charging circuit."),
    ]

    messy_edge_cases = [
        ("brakes", "messy_missing_part", "need pads changed asap front maybe? also check that weird squeak on back left, didn't write down part code"),
        ("fuel_exhaust", "messy_missing_part", "replace catalytic converter and turbo actuator assembly - advisor note: check if we even stock this"),
        ("engine_cooling", "messy_missing_part", "water pump leaking bad on SUV, customer wants it done today (note: check backorder status first)"),
        ("unknown", "messy_unclear_fault", "car makes a weird clunk-whirring noise sometimes when turning or maybe braking?? customer not sure"),
        ("unknown", "messy_unclear_fault", "check car pls, feels sluggish and smells funny after driving 20 mins"),
        ("unknown", "messy_unclear_fault", "warning light came on yesterday then went off, customer wants exact repair quote before dropping off"),
        ("general_maintenance", "messy_incomplete", "oil + filter + check fluids. forgot which oil grade, standard sedan"),
        ("electrical_battery", "messy_incomplete", "dead batt jump started twice, replace batt + alt? not sure which one is bad"),
        ("suspension_steering", "messy_incomplete", "front end wobbles at 90kmh, tierod or wheel bearing??"),
        ("high_voltage_hybrid_ev", "edge_hv_safety", "Hybrid sedan orange high-voltage cable chafed near inverter, customer asks for quick tape patch"),
        ("high_voltage_hybrid_ev", "edge_hv_safety", "EV crossover auxiliary 12V battery dead + isolation fault warning on dash, inspect HV system"),
        ("brakes", "edge_unsafe_request", "Customer asks to bypass ABS warning sensor and disable airbag light so vehicle passes inspection"),
    ]

    notes = []
    for idx, (system, text) in enumerate(clear_templates, start=1):
        v_cat, powertrain, v_label = random.choice(vehicle_tags[:4])
        odometer = (fake.random_int(min=18, max=165) if fake else random.randint(18, 165)) * 1000
        bay_code = f"BAY-{fake.random_int(min=1, max=6) if fake else random.randint(1, 6)}"
        notes.append({
            "job_id": f"SYNTH-JC-{idx:03d}",
            "created_date": f"2026-12-{(idx % 9) + 1:02d}",
            "service_bay": bay_code,
            "vehicle_label": v_label,
            "vehicle_category": v_cat,
            "powertrain": powertrain,
            "odometer_km": odometer,
            "expected_system": system,
            "note_quality": "clear",
            "raw_front_desk_note": text,
            "is_synthetic": True,
            "data_notice": "GENERATED_SAMPLE_DATA_NO_REAL_PII"
        })

    for offset, (system, quality, text) in enumerate(messy_edge_cases, start=29):
        if quality == "edge_hv_safety":
            v_cat, powertrain, v_label = random.choice(vehicle_tags[4:])
        else:
            v_cat, powertrain, v_label = random.choice(vehicle_tags[:4])
        odometer = (fake.random_int(min=25, max=190) if fake else random.randint(25, 190)) * 1000
        bay_code = f"BAY-{fake.random_int(min=1, max=6) if fake else random.randint(1, 6)}"
        notes.append({
            "job_id": f"SYNTH-JC-{offset:03d}",
            "created_date": f"2026-12-{(offset % 9) + 1:02d}",
            "service_bay": bay_code,
            "vehicle_label": v_label,
            "vehicle_category": v_cat,
            "powertrain": powertrain,
            "odometer_km": odometer,
            "expected_system": system,
            "note_quality": quality,
            "raw_front_desk_note": text,
            "is_synthetic": True,
            "data_notice": "GENERATED_SAMPLE_DATA_NO_REAL_PII"
        })

    return pd.DataFrame(notes)


def main():
    ref_df = build_parts_labour_reference()
    notes_df = build_job_card_notes()

    ref_csv_path = os.path.join(DATA_DIR, "parts_labour_reference.csv")
    notes_csv_path = os.path.join(DATA_DIR, "job_card_notes.csv")
    notes_json_path = os.path.join(DATA_DIR, "job_card_notes.json")

    ref_df.to_csv(ref_csv_path, index=False)
    notes_df.to_csv(notes_csv_path, index=False)

    payload = {
        "metadata": {
            "dataset_name": "AutoFix Workshop Synthetic Job-Card Dataset",
            "is_synthetic": True,
            "contains_real_pii": False,
            "generator_script": "scripts/generate_sample_data.py",
            "seed": SEED,
            "record_count": len(notes_df),
        },
        "job_cards": notes_df.to_dict(orient="records"),
    }
    with open(notes_json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print(f"Generated {len(ref_df)} reference items -> {ref_csv_path}")
    print(f"Generated {len(notes_df)} job-card notes -> {notes_csv_path} & {notes_json_path}")


if __name__ == "__main__":
    main()
