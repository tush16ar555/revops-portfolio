# Why Q3 2026 missed target: findings

*Tallowmere Systems is a simulated company and all of its data is generated.*

Q3 2026 booked $2.56M against a $2.98M target, a gap of $425K (85.8%). The record $14.16M of pipeline could not have closed that gap in time, and four problems reduced what did close: weak Events deals, slow replies to SMB leads, Enterprise deals stuck in Solution Fit, and higher discounts.

## The record pipeline was real, but it was for later quarters

- Only 3.9% of the pipeline created in Q3 was won in Q3. The share has been 3% to 5% in every closed quarter.
- 58% of it is Enterprise, where a won deal typically takes 4 to 6 months.
- Events supplied 17% of it, up from 6% to 9% before April.
- The miss is not new. Bookings have stayed between $2.52M and $2.74M for six quarters, while the target rose from $2.51M to $2.98M. This was the fourth miss in a row.

## Four causes, sized in Q3 bookings

| Cause | What changed | Evidence | Estimated Q3 effect (90% range) | Confidence |
|---|---|---|---|---|
| Slow first reply to SMB leads | Median first reply went from 5 hours to 29 hours in January 2026, for all four SMB sellers | 24.5% of SMB leads became deals within 45 days before January, 16.8% after (2,432 and 1,748 leads). Other segments did not change | $157K ($34K to $274K) | High |
| Enterprise deals stuck in Solution Fit | From April 2026, median time in the stage went from 38 to 72 days | 32% of deals stayed past 50 days before April, 72% after (223 and 78 deals). Worse for all four current sellers | $172K (-$279K to $589K) | High that it happened, low on the Q3 amount |
| Weak Events deals | Events leads more than doubled from April 2026, from about 110 to 265 a quarter | Events deals created since April won 14% (12 of 84), against 31% before (49 of 160). Other sources won 28% over the same months | $206K ($98K to $319K) | Medium to high |
| Higher discounts | Deals priced since July carry an average discount of 11.7%, against 9.5% before | Up in all three segments (1,179 and 284 deals). Larger discounts did not win more often | $61K (-$5K to $152K) | Medium |

**Do not add these up.** The estimates overlap, because some Events deals are also SMB or Enterprise deals. Their total also exceeds the gap. Read them as sizes to compare, not shares of $425K.

**Why the Enterprise range is so wide.** Enterprise won 13 deals in Q3, at about $82K each, so two or three deals either way swing the result. The slowdown itself is clear. Enterprise bookings were $1.07M, $238K below their average for the four quarters before.

## What is still exposed

- 45 Enterprise deals that entered Solution Fit since April are still there, worth $5.5M.
- 41 open deals came from Events, worth $2.5M. Counting them at the usual win rate would overstate Q4.
- SMB replies were still taking about 31 hours in October.

## Checked and ruled out

| Explanation | What the data shows |
|---|---|
| Too few leads | 1,222 leads in Q3 2026, against 861 a year earlier |
| Too little pipeline going in | 3.2x coverage at week 4, within the 2.3x to 3.5x of earlier quarters |
| A fall in overall win rate | 28.5% in Q3, 29.4% across the four quarters before |
| Losing more at the end | 74% of deals leaving Negotiation were won, the same as before |
| Sellers leaving | The same 12 sellers since April 2025. One left in February 2025 and was replaced |
| Sellers doing less | Activities per seller per week rose. Activities per open deal fell about 5% |
| A new competitor or price problem | Loss reasons kept roughly the same shares |
| Close dates being pushed more | About 10% of open deals moved out each week, in every quarter |

## What the causes point to

1. Set a same-day reply rule for SMB leads, with an alert when one is missed. Each quarter brings about 700 SMB leads, so closing the conversion gap would add about 50 deals.
2. Find out what is holding Enterprise deals in Solution Fit since April. The data shows where they stop, not why, so this starts with the four sellers and the 45 stuck deals.
3. Hold Events spending ($71K in Q3) until leads are qualified harder before they become deals.
4. Require approval for discounts above a set level. 23% of deals priced in Q3 carried 20% or more, against 12% before.

Costs, owners and expected return belong in the leadership memo.

## How far to trust this

- The start dates (January, April, July) were read off the data, not known in advance. The SMB and Enterprise shifts are too large to be chance. The Events and discount shifts are less certain.
- Amounts compare Q3 with what the earlier pattern would have produced. The method is in `python/size_causes.py`, and the raw output is in `causes.json`.
- Deals created before October 2024 are left out of created-date comparisons, because the ones that closed earlier are missing.
- The data shows what changed at the same time. It does not prove cause.

## Lead sources

| Source | Revenue won | Revenue rank | Win rate | Retention | Retention rank | Renewals |
|---|---|---|---|---|---|---|
| Outbound | $7.47M | 1 | 29% | 87.9% | 3 | 184 |
| Partner Referral | $3.27M | 2 | 45% | 83.1% | 7 | 139 |
| Organic Search | $2.88M | 3 | 31% | 83.2% | 6 | 165 |
| Paid Search | $2.59M | 4 | 31% | 89.3% | 2 | 124 |
| Events | $2.05M | 5 | 26% | 86.5% | 5 | 90 |
| Webinar | $1.24M | 6 | 29% | 81.6% | 8 | 65 |
| Paid Social | $0.90M | 7 | 25% | 91.4% | 1 | 70 |
| Content Syndication | $0.45M | 8 | 21% | 86.9% | 4 | 43 |

Revenue rank is solid, and retention rank is not. Sources differ by 10 points at most, which is within the noise for this many renewals, so do not move budget on retention alone. Partner Referral stands out: it wins 45% of deals and returned $28 for each campaign dollar, against $7 for Events. Its customers won since October 2024 have kept 75% of revenue so far, on 64 renewals, which is worth watching.
