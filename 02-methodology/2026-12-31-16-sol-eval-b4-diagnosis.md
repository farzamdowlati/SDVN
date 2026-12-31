# Sol evaluation of B4 diagnosis

**Date:** 2026-12-31

**Verdict:** Partly sound. B4 loses on Jain while migrating more; “too conservative” is not a convincing explanation. But more moves and different slot counts do not establish bad decisions or make credit assignment the leading cause.

## What exploration missed/confounded

- Jain is not B4’s training objective. No paired comparison of discounted return or its Jain, cost, overload, and remigration components.
- No audit of whether B1’s exact RSU–target choices survive B4’s top-3 restriction and mask. Slot IDs are state-dependent; histogram differences are not action-level errors.
- BC nonzero **training** accuracy misses held-out errors and false migrations on no-op ticks.
- Five eval seeds without paired uncertainty make `+.016` suggestive.
- B6 shows two moves can suffice; budget is not irrelevant.
- Empty OpenAlex search establishes no novelty.
- A 500-episode sanity run does not rule out undertraining on the real map.
- BC predicts teacher actions, not Q-values; it does not rule out function-class limits.
- The worse `+loads` DQN run shows adding loads did not rescue that run, not that observability is secondary.
- Changing gamma changes the objective as well as credit assignment.

## Single best next test

On identical held-out real-map traces, compare B4 against **B1 greedy restricted to B4’s legal actions**. Log excluded B1 choices and paired differences in discounted B4 return, decomposed by reward term. Higher greedy return exposes a feasible improvement under B4’s objective; a Jain win without a return win does not.

## Thesis wording

“B4 achieved lower Jain fairness than B1 while migrating more. Per-RSU loads improved behavioral cloning in these runs but did not rescue DQN; the experiments do not isolate the cause.”
