## Examination 6 · Capstone assessor key and three-tier defence anchors {#exam6-key}

**Exact numerical invariants:**
- `capstone30.py`: 12 origins (`2031-01..12`). Immutable first-release MAE: `h=1: £11,750` (`141,000/12`), `h=3: £19,750` (`237,000/12`), `h=6: £27,750` (`333,000/12`). Restated `h=1` MAE (Origin 10 `+£12k`): `£10,750` (`129,000/12`). Diagnostic ex-intervention `h=1` MAE (stripping Origin 7 `+£45k`): `£26,000/3` (`£8,666.67`).
- `benign26.py`: Trap portfolio net error `£0`, `L1 = £80,000`, `Linf = £40,000`, `matched_offset = £40,000`; aggregate-only rule misses it (`False`), dual-gate catches it (`True`).
- `perimeter27.py`: Continuing forecast `£500k`, continuing actual `£440k`, acquired `£90k` -> reported `+£30k` (`+£24/£m`) vs like-for-like `−£60k` (`−£60/£m`).
- `regime28.py`: 15 rising origins (`£4k` MAE, sufficient) vs 2 near-floor origins (`£28k` MAE, `INSUFFICIENT_SAMPLE_USE_SEPARATE_STRESS`).
- `lookback29.py`: Immutable original error `£80k`; data fix alone `+£40k`, model fix alone `+£30k`, interaction `+£5k`, combined error `£5k`, prospective holdout still mandatory before closure.

**Four Defence Questions — Full-Credit / Partial / Consequential-Error Anchors:**
1. *Reversal condition:* Full credit names the exact quantitative trigger ("Revoke conditional approval if 3 consecutive untouched prospective `h=1` origins exceed `£12,000` MAE after stripping verified external interventions"). Partial says "if errors rise later". Consequential error claims "retrospective restatement already fixed the miss".
2. *Least reliable result:* Full credit pinpoints `near_floor` (`n=2`) and the 4 overlapping post-regime-shift origins, explicitly refusing a tail significance claim. Partial mentions "small sample" vaguely. Consequential error quotes a naive i.i.d. p-value on `n=2` or `n=4`.
3. *10× smaller institution:* Full credit shows fixed-overhead automation (multi-agent infrastructure) becomes uneconomic relative to deterministic rules + ledger checks, single-facility concentration dominates variance, and SR 26-2 proportionality / manual dual-control reviews take precedence. Partial says "scale numbers by 0.1". Consequential error keeps identical complex agent staffing and threshold constants.
4. *Unsafe to automate:* Full credit identifies autonomous break closure (`AUTO_CLOSE`), post-hoc outlier exclusion, and overwriting immutable historical forecast scores — all require independent human governance sign-off. Partial says "final report". Consequential error automates model sign-off whenever aggregate net error falls below tolerance.
