# NEXT — active WBS checklist

Read this before every experiment/step. Do not jump to thesis writing while these are open.

## Current state
- Tier-1 synthetic SDVN simulator, B0–B5, stress sweep, oracle, 20-seed B4 check complete.
- Defensible Tier-1 finding: B1 budget-2 load Jain 0.965; B0 0.794; B4 below B1/B2.

## Open WBS items
- **WP5.1/5.2:** complete density × K × mobility × agent matrix, including B6 and B5/B4.
- **WP5.3:** ablations: recurrence, telemetry dropout, architecture/hyperparameters.
- **WP5.5/5.6:** Pareto and transfer/generalization analysis.
- **Real-map/SUMO Tier-1.5:** one held-out real-map window (LuST/InTAS), 3 controllers/15 RSUs, ~250 vehicles. **LuST 08:00 held-out done: B1 0.940 > B6 0.912 > B2 0.889 > B4 0.837 > B0 0.782.**
- **WP6:** Tier-2 Mininet-WiFi + Ryu validation (6.1 runner, 6.2 port policy, 6.3 replay, 6.4 fidelity comparison). **Acer Mint host ready at `192.168.1.77` (LAN; `wlp3s0` down). Handover fixed with `roam_switch` + `autoAssociation=False`; 5/5 recover (~0.23 s gap). 15-AP/3-controller scale runner verified; controller re-pointing produces no large blackout at 10 ms resolution (mean 24.5 ms vs baseline 20.2 ms). B4 checkpoint exported and 22-event schedule replayed: 22/22 controller changes, mean gap 15.7 ms, max 39.6 ms.**
- **WP7:** thesis tables/figures, BibTeX, threats to validity, supervisor sign-off.

## Gates
- Gate D: no final thesis before Tier-2 validation or a documented supervisor-approved scope exception.
- Do not claim blackout sensitivity from B1 load Jain; B1 is blackout-blind.
- Do not claim learned-policy superiority; B4 is below B1/B2 in tested cells.

## Immediate decision
Choose the next missing real-simulation step: SUMO/real-map Tier-1.5 or minimal Mininet-WiFi/Ryu Tier-2. Do not call it done until the WBS item is checked.
