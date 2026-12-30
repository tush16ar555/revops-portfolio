# Planted problems against the memo

*Tallowmere Systems is a simulated company. The settings were opened on 2026-12-30, after the memo was locked. The memo's fingerprints still match `MEMO_FINAL.md`.*

**Of six active problems, the memo found two, got two partly right and missed two.** It also correctly ruled out the seventh, which had been set to zero. The biggest true cause was Enterprise, and the memo caught only about half of its effect.

## Problem by problem

| Problem | What was planted | Start | What the memo said | Result |
|---|---|---|---|---|
| Slow replies to SMB leads | Reply time multiplied by 5.8 | January 2026 | 5 hours to 29 hours (5.8 times), from January | **Found** |
| Weak Events deals | 2.3 times the leads, and win odds cut by 60% (from 31% to about 15%) | April 2026 | Leads and spending doubled, wins fell from 31% to 14%, from April | **Found** |
| Enterprise trouble | Solution Fit takes 1.5 times as long, **and** win odds are cut by 34% (from 27% to about 20%) | April 2026 | Solution Fit went from 38 to 72 days (1.9 times), from April. No mention of a lower Enterprise win rate | **Partly found.** Right stage and date, delay overstated, win-rate drop missed |
| Higher discounts | About 5.6 points more, **Enterprise only** | January 2026, by deal created date | 2.2 points more, in all three segments, from July | **Partly found.** Real problem, wrong scope and start date |
| Events customers leave more | Odds of churn multiplied by 2.3 at renewal | Whole period | Not in the memo. The findings called differences between sources noise | **Missed** |
| Two sellers update close dates late | Oscar Varga and Umar Greer: about 39 days late on average, against 2 to 6 for the others | Whole period | Not in the memo. The findings checked only whether slipping had increased over time | **Missed** |
| Sellers leaving | Set to zero | None | Ruled out | **Correctly ruled out** |

## True effect on Q3 2026 bookings

| Problem | Memo estimate (90% range) | True average effect | How the estimate did |
|---|---|---|---|
| SMB replies | $157K ($34K to $274K) | $140K | Close |
| Events win rate | $206K ($98K to $319K) | $165K | Somewhat high, inside the range |
| Enterprise, delay only | $172K (-$279K to $589K) | $171K | Close, though the wide range means luck helped |
| Enterprise, delay and lower win rate | Not estimated | $352K | About half was missed |
| Discounts | $61K (-$5K to $152K) | $46K | Close in size, though spread over the wrong segments |
| Events churn and late close dates | Not estimated | $0 | They do not affect new bookings |
| **All planted problems together** | Not estimated | **$546K** | |

**How this was measured.** The generator was rerun 1,000 times for each case, with the same sellers and settings and one problem switched off. The effect is the average rise in Q3 bookings. Each figure is accurate to about $40K either way. The SMB, Enterprise and discount rows count only the segment affected, which removes noise from the others. The effects overlap, so the rows do not add up to the total.

## What this changes

- **Enterprise mattered most.** Its true cost was more than twice that of slow SMB replies. The memo put SMB first because that evidence was firmer, which was reasonable on the data it had, but it understated what Enterprise was worth.
- **Cutting Events spending would not raise bookings by itself.** With both the extra leads and the weak win rate removed, Q3 bookings hardly change (-$28K, within the margin of error). The gain needs a better win rate, as the memo says. The spending cut mainly saves money.
- **A discount limit is only needed in Enterprise.** The rises in SMB and Mid-Market were chance.
- **The memo was too cautious about the target.** Without the planted problems, an average Q3 would have booked about $3.35M, above the $2.98M target. The memo warned that fixing them might not be enough.
- **Bad luck played a part.** With every problem in place, an average Q3 would have booked $2.81M. The actual $2.56M was $250K lower, which is well within normal quarter-to-quarter variation.

## Named in the memo but not planted

- **Higher discounts in SMB and Mid-Market.** Chance, as above.
- **Most of the Q3 pipeline was for later quarters.** True, but it comes from how long deals take, not from a planted problem.
- **Bookings flat for six quarters while the target rose.** True of the data, but not planted. Lead volume grows steadily in the generator, so the flat line reflects the problems from 2026 and chance.

## Limits of this test

- The headline puzzle was chosen, not discovered. The generator drew random companies until one had record Q3 pipeline and a missed target; this was the 270th.
- The same AI system, Claude, wrote the generator and the analysis, in separate threads. The analysis threads were told not to open the settings, and the memo's thread states that it did not.
- One simulated company is one test. It does not show how the method would do on real data.
