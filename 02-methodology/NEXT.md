# NEXT — active WBS checklist

Read this before every experiment/step. Do not jump to thesis writing while these are open.

## Current state
- Tier-1 synthetic SDVN simulator, B0–B5, stress sweep, oracle, 20-seed B4 check complete.
- Defensible Tier-1 finding: B1 budget-2 load Jain 0.965; B0 0.794; B4 below B1/B2.

## Open WBS items
- **WP5.1/5.2:** bounded density × K × mobility × agent matrix done (`2026-12-31-22-wp5-matrix.md`; 12 cells, 216 rows; B4/B5 never beat B1; B2/B6 edge B1 in 2 cells; B4/B5 one seed/10 ep). Full seed-variance matrix still open.
- **WP5.3:** ablations: recurrence, telemetry dropout, architecture/hyperparameters. **B4 diagnosis done (`2026-12-31-15-b4-diagnosis.md`): dominant cause reward/optimization; 500 ep .816, obs+loads .792; BC same obs .914, +loads .930 vs B1 .944; B4 87% no-op.**
- **WP5.5/5.6:** Pareto and transfer/generalization analysis.
- **Real-map/SUMO Tier-1.5:** SUMO 1.18 + **two scenarios on Acer** (`/opt/sumo-scenarios`): LuST and InTAS, 175 s at 08:00. **LuST: B1 0.943 > B6 0.912 > B2 0.884 > B0 0.807. InTAS: B1 0.937 > B6 0.857 > B2 0.816 > B4 0.751 > B0 0.670.** Earlier WSL LuST windows: 08:00/175s B1 0.944 > B6 0.912 > B2 0.884 > B4 0.801(seed0) > B0 0.782; 18:00/60s B1 0.939 > B4 0.922 > B6 0.895 > B2 0.862 > B0 0.808. Report `2026-12-31-14-sumo-scenarios.md`.
- **WP6:** Tier-2 Mininet-WiFi + Ryu validation (6.1 runner, 6.2 port policy, 6.3 replay, 6.4 fidelity comparison). **WP6.1–6.4 done as scope-limited control-plane/timing pilot**: handover 5/5 recover (~0.23 s gap); 15-AP/3-controller controller re-pointing mean gap 24.5 ms vs baseline 20.2 ms; B4 schedule 22/22 changes, mean gap 15.7 ms; fidelity/limits in `2026-12-31-10-wp64-fidelity.md`.
- **WP7:** thesis tables/figures, BibTeX, threats to validity, supervisor sign-off.

## Gates
- Gate D: no final thesis before Tier-2 validation or a documented supervisor-approved scope exception.
- Do not claim blackout sensitivity from B1 load Jain; B1 is blackout-blind.
- Do not claim learned-policy superiority; B4 is below B1/B2 in tested cells.

## Immediate decision
Choose the next missing real-simulation step: SUMO/real-map Tier-1.5 or minimal Mininet-WiFi/Ryu Tier-2. Do not call it done until the WBS item is checked.
