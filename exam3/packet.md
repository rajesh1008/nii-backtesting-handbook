## Examination 3 · Mechanism and boundary failure (Chapters 11–15) {#exam-three}

**Prerequisites:** Chapters 11–15. **Time estimate:** 90 minutes. **Permitted aids:** Python standard library, calculator, data dictionary. Do not inspect `assessor/exam3/key.md` until your submission is complete.

**Scenario.** A domestic commercial facility opens leap February 2032 (29 days, Actual/365 Fixed) at **£100 million** under a stepped tier tariff: balances at or above **£100 million** earn **500 bp**; balances strictly below **£100 million** earn **400 bp**. On **15 February** (after 14 full days at £100 million), the borrower makes a voluntary **£20 million** paydown, leaving **£80 million** for the remaining 15 days. Separately, desk `D-RES` shows an unexplained **−£30,000** monthly residual across a £120 million floating book (600 bp loan rate) with no verified principal control total yet delivered.

**Required outputs:**
1. Implement the exact daily stepped-rate accrual and an independent day-by-day oracle.
2. Quantify the exact rational error of (a) the average-balance approximation and (b) the month-end equal-month approximation.
3. Classify the −£30,000 residual before and after discriminating evidence arrives, naming one falsifiable counterfactual.
4. State a reasoned method choice and closure gate.

```text
Exact daily stepped NII (GBP fraction) _
Average-balance proxy & error __________
Month-end equal-month proxy & error ____
Pre-control residual status & owner ____
Post-control split (booking / curve) ___
Falsifiable counterfactual _____________
Closure gate & method recommendation ___
```
