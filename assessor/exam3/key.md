## Examination 3 · Assessor key and marking scheme {#exam3-key}

**Exact daily stepped accrual (14 days @ £100m/500bp + 15 days @ £80m/400bp on ACT/365F):**
`(100 × 500 × 14 + 80 × 400 × 15) × 100 / 365 = 118,000,000 / 365 = £23,600,000 / 73` (`£323,287.6712...`).

**Average-balance proxy:** Average balance is `(14×100 + 15×80)/29 = 2600/29 ≈ £89.66m`, which falls strictly below the £100m whole-balance tier threshold. Pricing all 29 days at 400 bp gives `2600 × 400 × 100 / 365 = £20,800,000 / 73` (`£284,931.51`). Proxy error is **`−£2,800,000 / 73`** (`−£38,356.16`), exactly 100 bp lost on £100m across the first 14 days!

**Month-end equal-month proxy:** `£80m × 400bp / 12 = £800,000 / 3` (`£266,666.67`), error **`−£12,400,000 / 219`** (`−£56,621.00`).

**Residual disposition:** Before principal control and floating-rate mark verification, status MUST be **`UNRESOLVED`** (`−£30,000`), retaining both `rate_curve` and `booking` hypotheses and blocking closure. With `principal_gap_m = 0`, `floating_rate_gap_bp = -30`, `fixed_cohort_gap_gbp = 0`, status resolves to `RESOLVED_RATE_CURVE`. In the **retest**, `fixed_cohort_gap_gbp = -5000` **disconfirms** a pure floating-curve explanation (`status = DISCONFIRMED`, returning `−£30,000` to `UNRESOLVED` for calendar/mapping investigation). For the retest excess-only tier at £90m threshold (day 22 paydown: 21 days at £100m with £10m excess @ 500bp + £90m @ 400bp, 8 days at £80m @ 400bp): exact accrual is `(21×(90×400+10×500) + 8×80×400)×100/365 = (861,000 + 256,000)×100/365 = £22,340,000 / 73` (`£306,027.40`).

**Near-miss warning:** Using the exact average balance `2600/29` with a 500 bp rate (guessing the opening tier instead of the average-balance tier) gives `+£32,876.71` error in the opposite direction — still failing the boundary test. **Mastery gate:** ≥ 85/100, ≥ 50% on every dimension, zero critical errors (closing an unresolved residual or using the implementation as its own oracle fails immediately).
