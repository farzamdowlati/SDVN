# WSL + SUMO setup and baby-step trace extraction

**Date:** 2026-12-29  
**Machine:** WSL2 Debian 13 (4 vCPU, 11 GiB RAM, 955 GiB disk), host Core i7 7th gen / 16 GB.  
**Repo clone:** `~/farzams-thesis` on WSL.

## Installed/verified

- `sumo` 1.18.0 and `netconvert` 1.18.0.
- `numpy` 2.2.4; `traci` imports successfully; `git` available.
- Apt sources switched to the ArvanCloud Debian mirror because deb.debian.org downloads were slow/unreliable from this network.

## Baby tests

1. `netgenerate --grid --grid.number=3 --grid.length=150` produced a 3×3 test network.
2. Bare headless `sumo` run on the network succeeded.
3. A generated 10-vehicle route file ran with `--fcd-output`; 135 FCD vehicle records.
4. TraCI loop produced 342 vehicle-position rows over 10 s.
5. `02-methodology/realmap/extract_sumo_trace.py` was copied to WSL and tested:
   - `rsus.csv` generated from the 9 grid junctions.
   - Output `trace.csv` had 342 rows with `tick, vehicle, x, y, speed, road, rsu_id`.
   - First rows mapped vehicles to `rsu0` correctly.

## Final code added

- `02-methodology/realmap/extract_sumo_trace.py`
  - Runs SUMO via TraCI.
  - Emits CSV or JSONL: tick, vehicle, x, y, speed, road, optional nearest `rsu_id`.
  - Accepts a JSON/CSV RSU-position file.
  - This is the Tier-1.5 bridge for a real-map trace.

## Next

- Choose one real-map scenario/window (LuST/InTAS or equivalent small map) and run the same extractor; validate trace size and RSU mapping before any simulator comparison.
