## Cohort continuity and censoring · record {#cohort-sheet}

Use [13.11](#c13s11), [13.12](#c13s12) and [13.13](#c13s13). Complete every line before running `Continuity.ipynb`. Record the observed counts separately from any conditional survival estimate.

```text
Opening register / total £m ____________
Unit of survival (contract / money) ____
External boundary and transfer check ___
Conversion evidence / effective instant
Last verified date / censoring cause ___
Within-interval event order ____________
Bounds [lower, upper] / point estimate _
Decision sensitivity across bounds _____
```

## Behaviour parameter evidence · packet {#parameter22}

Use [13.14](#c13s14), [13.15](#c13s15) and [13.19](#c13s19) alongside [domestic savings](#price-paper). Record the assumption version, replacement offer, capacity limit and management response on separate lines.

```text
Assumption family (price / decay / prepay)
Starting register / effective period ____
Rate series / cut / active minimum ______
Replacement offer / capacity / overflow _
Group boundary / internal access date ___
Signed forecast vs policy replay ________
Management response and owner ___________
Falsifiable retest case _________________
```

## Sound specialist transfer · learner packet {#sound22}

Use [13.19](#c13s19). Work the first packet before opening the second envelope or checking the reference below.

Sound lends £48 million at nine per cent and £12 million at five per cent, funded by £60 million at three per cent across three equal months. The signed forecast continues both loans throughout. Policy requires a verified binding notice delivered by noon UTC on the working day before issue.

* **First envelope.** The servicing contractor acknowledges a binding full-repayment notice for the second opening at 09:00, the credit officer verifies at 10:00 and the forecast owner receives it at 11:00. The draft planning sheet assumes full placement of £48 million at six per cent immediately. The archived run continues the loan without an override. Actual repayment settles before the second opening; £24 million is placed in a new loan at six per cent and £24 million in cash at two per cent for the remaining two months.
* **Second envelope.** A credit-approved borrower list in force before the forecast lock caps replacement lending at £24 million and routes excess funds to two per cent cash. Under Sound’s policy this approved list supersedes the draft planning sheet.

```text
Original forecast / actual / signed miss
First policy replay (notice, full 6%) __
Second policy replay (notice + £24m cap)
Interaction check (cap without notice) _
Earliest detective control _____________
Evidence that would reverse the finding
Closure gate before next issue _________
```

### Blind Sound transfer · changed evidence {#sound22-change}

Rework Sound under three changed conditions without consulting the code first: (a) the borrower’s binding notice specifies the **third** opening rather than the second; (b) delivery to the forecast service arrives at **12:01 UTC**; and (c) the credit-approved replacement cap is **£36 million** rather than £24 million. State the eligible policy replay, the issued score, the diagnostic value of applying the notice and cap together, and the accountable owner for the delivery delay.

## Commercial plan bridge · P22 workpaper {#plan22}

Use [14.1](#c14s01), [14.2](#c14s02) and [14.3](#c14s03). Preserve the signed 18 December 2030 noon UTC issue (£360,000 income, £120,000 funding expense, £240,000 net interest). Complete all four cells and the separate ledger control before testing the 150 bp candidate spread.

```text
Signed issue (18 Dec 2030 12:00Z) ______
Planned / curve | Planned / observed ___
Delivered / curve | Delivered / observed
Separate certified ledger (inc / exp) __
Ordered bridge (vol first vs rate first)
Three-line bridge (vol / mkt / joint) __
150 bp candidate opening diff & residual
Paid-rate bypass test result ___________
Third-customer distinguishing test _____
```

## Continuity, Quay, Sound and P22 · reference and marking {#continuity-key}

**Cohort, bounds and censoring.** In 13.11 opening stock and closing stock both equal £120 million; original contract survival is three quarters (3/4) and opening-money survival is one half (1/2) on stipulated external departure. Reversing concentration (D leaves with £10m) keeps contract survival at 3/4 and raises opening-money survival to 11/12 (about 91.67%). In 13.12 B’s first path (`-25, +25`) bounds original money at `[5, 5]`; the second path (`+20, -25, -20, +25`) bounds it at `[0, 5]`. Reordering `+30, -30` versus `-30, +30` changes the upper bound from 30 to 0 while leaving the lower bound at 0. In 13.13 the six-contract March estimate under conditional representativeness is `5/6 × 5/5 × 2/4 = 5/12` (about 41.67%), within model-free bounds `[2/6, 3/6]`. Moving one censored contract earlier lowers March’s estimate to `5/18`. When the risk set empties with an unknown survivor remaining, later point estimates are undefined (`None`); when all original contracts are confirmed closed, uninterrupted survival remains `0`.

**Decay cost and group transfer.** In 13.14 quarterly expense is £674,400 under the twenty-percent monthly decay plan and £696,000 under the realised path (adverse £21,600 driven by paid openings of £30m vs £24m in February and £48m vs £43.2m in March). Setting the March closing balance to zero leaves the quarterly bill at £696,000 and raises `closing_need` from £60m to £120m. Capping the 420 bp replacement offer at £45m with 600 bp overflow adds £4,500 (total £700,500); without an overflow source the calculation holds (`unfunded`). In 13.15 moving £30m to the overseas subsidiary reduces monthly group NII by £75,000 without internal access (domestic −£60,000, overseas −£15,000), by £30,000 with day-one internal access (domestic −£45,000, overseas +£15,000 at 360 bp internal), and by £31,500 when access starts on day two (domestic −£45,500, overseas +£14,000). Changing the internal price to 400 bp shifts £10,000 between legal entities and leaves the −£30,000 group delta unchanged.

**Quay and capped reinvestment.** In 13.16–13.18 Quay’s six-month net interest is £1,800,000 without notice, £1,350,000 with timely notice and immediate five-percent reinvestment, and £1,200,000 actual after July cash placement at two per cent (July NII is exactly zero: £100,000 cash + £100,000 small loan − £200,000 funding). Timely notice removes £450,000 of the £600,000 miss; the July delay accounts for the remaining £150,000. Among the five notice files, `omitted` alone triggers an exception (`eligible=True`, `used=False`); `batch` (12:01 UTC) misses the service cut and points to an upstream handover question; `conversation` is non-binding. At probability 60% and £30m placement limit, probability-weighted NII is £1,395,000 versus £1,485,000 under the average-receipt shortcut (+£90,000 overstatement; peak at `p=1/2` is £112,500 for limit £30m, and at `p=3/5` across limits `0..60` the peak is £108,000 at limit £36m).

**Sound transfer and blind change.** In [Sound](#sound22), continuing forecast NII is £780,000 (`3 × (£360k + £50k − £150k)`). Actual NII is £380,000 (`£260k + 2 × £60k`), giving a signed score of −£400,000. First policy replay (timely notice, full £48m at 6%) yields £540,000 (`£260k + 2 × £140k`, cutting the gap by £240,000). Second policy replay (timely notice plus approved £24m cap) yields £380,000 (cutting the remaining £160,000). Applying the £24m cap without the notice yields £780,000 (zero effect because no cash is projected to return). In the [blind change](#sound22-change), delivery at 12:01 UTC misses the noon lock, so the eligible policy replay remains £780,000 (no engine exception; investigate upstream delivery delay). For a third-opening repayment, one month changes instead of two: diagnostic notice at full 6% gives £660,000 (−£120,000) and adding the £36m cap (putting £12m into 2% cash for one month, losing £40,000) gives £620,000.

**P22 plan bridge.** Original signed issue is £240,000 (£360,000 income less £120,000 funding). Four cells at 200 bp spread: planned/curve £240,000, planned/observed £320,000, delivered/curve £160,000, delivered/observed £230,000. Relative to original: volume −£80,000, reference path +£80,000, interaction −£10,000, signed score −£10,000; market effect on delivered volumes is +£70,000 (never add both +£80,000 and +£70,000). At 150 bp candidate spread, cells are £210,000, £290,000, £140,000 and £210,000, leaving an opening difference of −£30,000 against the signed £240,000 and a certified-ledger residual of +£20,000 (£5,000 in February, £15,000 in March). Directly supplying realised customer rates (`paid`) bypasses the spread completely and returns £230,000 even under a broken spread. Customer C drew on schedule in March, where the 200 bp contract yields £80,000 against £75,000 under 150 bp, separating spread error from delayed origination.

**Marking criteria (100 points; mastery gate 85, minimum half credit per dimension, zero critical errors).** Domain model and assumptions (20): distinguish stock vs cohort, facility vs drawing, binding notice vs conversation, and external vs internal boundaries. Quantitative correctness (20): exact rational arithmetic across bounds, censoring, replacement bills, Quay option gap, Sound replays and P22 four-cell reconciliation. Reproducible implementation (15): independent check without calling the target function as its own oracle and rejection of future inputs at issue. Independent challenge (15): isolate interaction, test paid-rate bypass and supply a falsifiable observation reversing the diagnosis. Operating controls (15): preserve immutable original score, separate service defects from upstream handover delays and specify closure gates. Explanation and transfer (15): clean Sound transfer under changed dates/cuts/limits. **Critical failures:** overwriting an issued forecast score with a conditional replay, admitting a post-lock rate or notice into an issue reproduction, adding both market definitions simultaneously, or closing a pricing enquiry via a direct paid-rate bypass.

## Moor Commercial transfer · learner packet {#moor-transfer}

Use [14.16](#c14s16). Moor Commercial locks its quarterly sterling equipment-finance forecast on **20 March 2031 noon UTC** across four **£10 million** facilities (`A, B, C, D`): planned starts `[1, 1, 2, 3]`, delivered starts `[1, 2, 3, 3]`, curve `[400, 400, 400]` bp, observed `[400, 450, 500]` bp, contract spread **250 bp**, base funding **220 bp** up to a **£30 million** cap, overflow funding **340 bp** above £30 million, and an authorised **−50 bp** concession on Customer B across its two active months.

```text
Planned/curve (pp) & Planned/obs (pr) __
Delivered/curve (dp) & Deliv/obs _______
Concession effect on B (2 months) ______
Four-part additive bridge check ________
Overflow cap impact in Month 3 _________
Reusable vs redesigned code layers _____
```

**Moor Commercial reference:** `pp = £312,500`; `pr = £1,075,000/3` (`£358,333.33`); `dp = £722,500/3` (`£240,833.33`); `dr_no_conc = £282,500`; `dr_actual = £822,500/3` (`£274,166.67`). Total score `−£115,000/3` = volume `−£215,000/3` + market on plan `+£137,500/3` + joint `−£12,500/3` + concession `−£25,000/3`.