# Assumes 1-hour log intervals and 
# Simulated/synthetic dataset only — not employer telemetry.

import csv
limits = {'voltage':(10780, 11220),
              'current':(0, 472.4),
              'kwh':(4250, 8075),
            }

BASELINE_EFF = 0.43                     # ~43% baseline electrical efficiency
GAS_LHV = 10.0                          # ~10 kWh / Sm3
BASELINE_YIELD = BASELINE_EFF * GAS_LHV # 4.30 kWh / Sm3

GAS_WARN_DEV = 0.05                     # +/- 5% warning band
GAS_CRIT_DEV = 0.08                     # +/- 8% critical band
MIN_TRACKED_KWH = 4250                  # ~50% load (linear model weakens below this)
IDLE_LEAK_THRESHOLD = 0.5

def check_reading(x,value:float):
    c = x.lower()
    if c in limits:
        if   value < limits[c][0] or value > limits[c][1] :
            return True
    else: print(f'{x} is an unknown parameter')

def check_gas_and_yield(kwh: float, gas_flow: float) -> str | None:
    if kwh < 0 or gas_flow < 0:
        return f"CRIT_SENSOR_NEGATIVE (kwh={kwh:.1f}, gas={gas_flow:.1f})"

    if kwh == 0:
        if gas_flow > IDLE_LEAK_THRESHOLD:
            return f"CRIT_IDLE_GAS_LEAK ({gas_flow:.1f} Sm3/h at 0 kWh)"
        return f"OFFLINE"

    if gas_flow == 0:
        return f"CRIT_GAS_METER_ZERO (0.0 Sm3/h at {kwh:.1f} kWh)"

    yield_val = kwh / gas_flow
    expected_gas = kwh / BASELINE_YIELD
    dev = (gas_flow - expected_gas) / expected_gas
    excess_gas = gas_flow - expected_gas

    if kwh < MIN_TRACKED_KWH:
        return (
            f"INFO_LOW_LOAD_SKIPPED_EFF "
            f"(kwh={kwh:.1f} < {MIN_TRACKED_KWH}, yield={yield_val:.2f} kWh/Sm3)"
        )

    if dev > GAS_CRIT_DEV:
        return f"CRIT_HIGH_GAS (+{dev:.1%}, {excess_gas:+.1f} Sm3/h, yield={yield_val:.2f} kWh/Sm3)"
    if dev > GAS_WARN_DEV:
        return f"WARN_HIGH_GAS (+{dev:.1%}, {excess_gas:+.1f} Sm3/h, yield={yield_val:.2f} kWh/Sm3)"
    if dev < -GAS_CRIT_DEV:
        return f"CRIT_LOW_GAS ({dev:.1%}, {excess_gas:+.1f} Sm3/h, yield={yield_val:.2f} kWh/Sm3 — check meter/LHV)"
    if dev < -GAS_WARN_DEV:
        return f"WARN_LOW_GAS ({dev:.1%}, {excess_gas:+.1f} Sm3/h, yield={yield_val:.2f} kWh/Sm3)"
    return None



def plant_readings():    
    with open('plant_logs.csv') as infile:
        for row in csv.DictReader(infile):
            
            try:
                gas_data = check_gas_and_yield(float(row["kwh"]), float(row["gas_flow"]))
                if gas_data:
                    print(f'{gas_data} at {row["hour"]}')
                if gas_data != 'OFFLINE':
                    for x in limits:
                        if check_reading(x,float(row[x])) :
                            print(f'{x} Warning ({float(row[x])}) at {row["hour"]} ')
    
            except (KeyError, ValueError, TypeError) as err:
                print(f'[{row.get("hour", "UNKNOWN")}] DATA_ERROR: skipped row ({err})')
                continue

plant_readings()