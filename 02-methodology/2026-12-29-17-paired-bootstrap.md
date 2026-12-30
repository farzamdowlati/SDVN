# Paired bootstrap: B4 vs B1/B2 at 0.95 utilization

**Date:** 2026-12-29  
**Purpose:** replace overlapping-CI reasoning with paired bootstrap differences on matched eval seeds.  
**Raw results:** `02-methodology/sim/b4-paired-bootstrap-results.json`  
**Runner:** `02-methodology/agents/paired_bootstrap_b4.py`

## Results

Paired differences are computed per training seed as the mean over the five matched eval seeds (100–104); 10,000 bootstrap resamples over the 20 training seeds.

| Blackout | Comparison | Mean difference | 95% CI | P(B4 worse) |
|---:|---|---:|---:|---:|
| 0 ms | B4 − B1 budget-2 | -0.0600 | [-0.0676, -0.0523] | 1.000 |
| 0 ms | B4 − B2 threshold | -0.0118 | [-0.0194, -0.0042] | 0.999 |
| 1000 ms | B4 − B1 budget-2 | -0.0697 | [-0.0889, -0.0512] | 1.000 |
| 1000 ms | B4 − B2 threshold | -0.0559 | [-0.0752, -0.0375] | 1.000 |

## Conclusion

B4 is worse than B1 and B2 at both blackout levels on matched eval seeds. The mean differences are negative and all 95% CIs exclude zero. Some individual B4 seeds can reach or exceed B1, but the distribution mean is lower.
