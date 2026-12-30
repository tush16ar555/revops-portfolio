# Commission plans: findings

Tallowmere Systems is a simulated company. Figures replay deals won in 2025Q4 to 2026Q3 using the inputs saved in `commission_model.xlsx`.

**Recommendation: pay a share of gross profit, by margin band. Do not add an accelerator that is measured each quarter.**

| | Flat | Accelerator | Margin plan |
|---|---|---|---|
| Commission for the year | $697,143 | $784,737 | $696,259 |
| Share of bookings | 6.7% | 7.6% | 6.7% |
| Pay lost by a seller who gives 10 more points of discount (company loses 15.2% of gross profit) | 11.1% | 11.1% | 15.2% |
| Extra pay for closing a deal in a strong quarter instead of a weak one | 0% | 50% | 0% |
| Correlation of pay with quota attainment, by seller | 1.00 | 0.97 | 0.99 |

Flat scores 1.00 by design, because each team's rate is set from its quota.

## Why

- **The accelerator mostly paid for timing.** It cost $87,594 more than flat, and 68% of that premium went to sellers who finished the year under quota. One seller, Wes Fontaine, took $33,917 of it with 99% attainment for the year. Measuring the same tiers over the year would have cost $8,309.
- **That result varies by year.** In the four quarters before, 20% of the premium went to sellers under quota.
- **The margin plan costs the same as flat and matches the company's interest on discounts.** On the test deal, a flat-rate seller breaks even on 10 more points of discount if the chance of winning rises 12.5%. The company needs 17.9%. Under the margin plan the seller needs 17.9% too.
- **Discounts show no clear link to winning.** Across 1,402 closed deals that reached Proposal, 10 more points of discount goes with about a 3% relative rise in win chance (95% range: -3% to +10%), after allowing for segment and product. This is an association, not a test.
- **Discounts five points lower would be worth about $303,000 a year in gross profit**, even with 3% fewer wins. The margin plan would then pay sellers about $58,000 more. The company breaks even at about 7% fewer wins.

## Costs and risks

- The margin plan pays about 32% less for Fleet Suite than for Dispatch Plus at the same deal value. If Fleet Suite is a strategic product, give it its own rate.
- The model replays past deals. It does not show that sellers would discount less under a margin plan, so try it with one team for two quarters first.
- Attainment was 82% of quota, so every plan pays below target commission. A quota review matters as much as the plan.
- Commission rates, tiers, margin bands and scenarios are project assumptions. Base salary, manager overrides, clawbacks and renewals are left out.

## Reproduce

From the parent folder: `python3 commission/build_workbook.py data out.xlsx`, then `python3 commission/add_pivots.py out.xlsx` (needs LibreOffice), then recalculate by opening and saving. `python3 commission/verify.py data out.xlsx` recomputes every scenario total from the CSVs and compares. The accelerator figures by year and the discount regression were run separately and are not in the workbook.
