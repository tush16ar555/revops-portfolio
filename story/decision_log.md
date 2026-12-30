# Decision log

*Tallowmere Systems is a simulated company and all of its data is generated.*

The project was built on 30 December 2026. The simulated "today" is 28 October 2026, week 4 of Q4.

## Choices that shaped the project

| # | Decision | Why | What it costs |
|---|---|---|---|
| 1 | Generate the data instead of using a public set | The question needs stage history, weekly snapshots, quotas and activities, which the common public set does not have | Results show method, not real business impact |
| 2 | Give planted problems random sizes, possibly zero, and seal the settings until the memo was final | Otherwise the analysis would only confirm what was already known | The comparison may show mistakes, and it is published either way |
| 3 | Count bookings as first-year value of new deals | Quotas are set that way | Renewals are reported separately |
| 4 | Write the forecast method and the decision rule before the data existed | It stops the choice of method from following the results | Five versions added later did not count towards the choice |
| 5 | Keep history in SQL and put only the live quarter in the CRM | HubSpot may not accept imported historical stage dates | Trend reports sit outside the CRM |

## Choices made during the analysis

| # | Decision | Why |
|---|---|---|
| 6 | Measure stage time by the date a deal entered the stage | By exit date the Enterprise slowdown is invisible, because stuck deals have not exited |
| 7 | Leave out deals created before October 2024 when comparing by created date | Deals that closed earlier are missing, so the group is not complete |
| 8 | Recommend the four-quarter average as the forecast | It was off by 2.6% on average. The logistic model was off by 17% and stage-weighted pipeline by 60% |
| 9 | Recommend the margin commission plan, tried with one team for two quarters first | It costs the same as the flat plan and makes a discount cost the seller what it costs the company. The model replays past deals and cannot show changed behavior |

## Choices made in the memo

| # | Decision | Why |
|---|---|---|
| 10 | Put SMB replies first, although Enterprise and Events have larger estimates | The SMB evidence is firmest, the fix is cheap, and the Enterprise range includes zero |
| 11 | Cut Events spending to its level before April, instead of holding all of it as the findings suggested | Events still wins deals. Twice the spending in April to June brought 5 wins so far, against about 8 a quarter before, so the extra spending is the weak part |
| 12 | Say that the $206K for Events returns only if the win rate recovers | A smaller budget saves money, but does not by itself win more deals |
| 13 | Do not add the four estimates up | Some deals sit in more than one group, and the total would exceed the $425K gap |
| 14 | Set the discount limit at 20% | In Q3, 16 won deals went above it. Holding them to 20% would have added $62K. That gain disappears if about a tenth of their value is lost |
| 15 | Raise the 2027 target as a risk | The best quarter was $2.74M with the same 12 sellers. Fixing every problem might still not reach $2.98M |
| 16 | Keep the memo dated 28 October and leave out the Q4 result | The result came later. It is in [the quarterly close](../forecast/quarterly_close_2026Q4.md) and in the walkthrough |
| 17 | Leave the commission plan out of the memo's four changes | It answers a different question, and it needs a trial first |

## How the costs were estimated

These are planning assumptions, not company data.

| Change | Calculation | Cost |
|---|---|---|
| Same-day SMB replies | 60 hours of Sales Operations time at $60 | $3,600 once |
| Lead responder, if needed | SMB base salary of $52,000 plus 25%, for one quarter | $16,250 a quarter |
| Enterprise deal review | 45 deals, one hour each, three people at $100 | $13,500 once |
| Events spending | $70,880 in Q3, less the $26,488 average of the six quarters before April | $44,392 saved a quarter |
| Discount approval | About 50 requests a quarter, half an hour each, at $100 | $2,500 a quarter |

## Changes to the plan

| Change | Reason |
|---|---|
| The seller hiring question was answered as an extra request | It covers the recruitment part of the role. It also ruled out hiring as a cause, because the same 12 sellers have been in place since April 2025 |
| The dashboard was built as a web page first | Tableau Public needs a personal account. The data files and view designs for it are ready |
| The CRM was designed and checked outside HubSpot first | HubSpot needs a personal test account. Most of it now runs in one. The [CRM README](../crm/README.md) lists what does not |
