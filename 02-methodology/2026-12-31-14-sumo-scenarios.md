# SUMO install + two scenarios (LuST, InTAS) run

**Date:** 2026-12-31  
**Host:** Acer `192.168.1.77`  
**SUMO:** `1.18.0` (`/usr/bin/sumo`)  
**Scenarios on Acer:** `/opt/sumo-scenarios/LuSTScenario` (`449M`), `/opt/sumo-scenarios/InTAS` (`978M`)

## Download/install

- `apt-get install sumo sumo-tools` → RC 0.
- Cloned `https://github.com/lcodeca/LuSTScenario` and `https://github.com/silaslobo/InTAS` (`--depth 1`).
- Configs: `LuSTScenario/scenario/dua.static.sumocfg`, `InTAS/scenario/InTAS_full_poly.sumocfg`.
- Generated 15-RSU grid for InTAS from network boundary; reused `lust_rsus15.csv` for LuST.

## Extraction runs

Both via `extract_sumo_trace.py` + TraCI, `--begin 28800 --end 28975 --step-length 1.0`:

| Scenario | Rows | RSUs | CSV |
|---|---:|---:|---|
| LuST | 106,659 | 15 | `realmap/data/lust_28800_175s.csv` |
| InTAS | 47,161 | 15 | `realmap/data/intas_28800_175s.csv` |

Built loads:
- `lust_acer_28800_175s_loads.json` (mean vehicles/tick `609.5`; old WSL LuST file preserved separately at `1552.6`).
- `intas_28800_175s_loads.json` (mean `269.5`).

## Results (5 eval seeds, target util 0.95)

### LuST (fresh Acer extraction)

| Policy | Jain | served frac | migrations |
|---|---:|---:|---:|
| B0 | 0.8067 | 0.6908 | 0.0 |
| B1 | 0.9434 | 0.7814 | 7.4 |
| B2 | 0.8843 | 0.7775 | 11.0 |
| B6 | 0.9120 | 0.7810 | 2.6 |

### InTAS

| Policy | Jain | served frac | migrations |
|---|---:|---:|---:|
| B0 | 0.6698 | 0.5871 | 0.0 |
| B1 | 0.9367 | 0.7786 | 7.2 |
| B2 | 0.8161 | 0.7573 | 11.4 |
| B6 | 0.8567 | 0.7718 | 3.4 |
| B4 (200-ep seed0) | 0.7511 | 0.6846 | 13.4 |

## Reading

- Both scenarios run end-to-end and produce traces.
- B1 is first on Jain in both; InTAS confirms the LuST ordering B1 > B6 > B2 > B4 > B0.
- B4 is below all heuristics in InTAS; no learned-policy win.
- Fresh LuST vs old LuST differ in absolute vehicle count (`609` vs `1553`) but rankings agree; preserve old file, report the scale difference as a provenance issue.
