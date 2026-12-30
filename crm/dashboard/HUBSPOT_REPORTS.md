# Hygiene dashboard, goals and forecast settings in HubSpot

**A first version is live in the HubSpot test account**, with three reports: deals failing a check by seller, value of those deals by issue, and the list of deals to fix. It shows the same 12 deals and $424,433 as the audit. The [web version](https://claude.ai/artifact/NPEXMkZVjdXyf5tCrWbpRi) has more views of the same data.

![Dashboard in HubSpot](../screenshots/8_hygiene_dashboard_in_hubspot.jpg)

The reports filter on Hygiene issues, which the audit writes, so they stay as they are until the audit runs again. Live date rules would flag most imported deals, because the data stops in October 2026.

**Not set up:** the other reports below, goals, forecast categories and the Monday email.

## Full design: Pipeline hygiene

Filter on every report: pipeline is New Business, stage is an open stage.

| Report | Type | Setup |
|---|---|---|
| Deals failing a check | Single number | Count of deals where Hygiene issues is known, or Activity check or Field check is not Clean |
| Value of those deals | Single number | Sum of Amount, same filter |
| Failing deals by seller | Bar | Count by Assigned seller, same filter |
| Close date in the past | Table | Close date is before today. Columns: deal, seller, stage, amount, close date |
| Quiet for more than 21 days | Table | Last activity more than 21 days ago. Sort by amount |
| Deals missing a required field | Table | Any required field is unknown |
| Open workflow tasks by seller | Bar | Tasks not completed, by assigned user |
| Failure rate by week | Line | Needs history, so start it at launch. HubSpot cannot backfill it |

The Hygiene issues field is a snapshot written by the audit. After launch, refresh it by running the audit again or drop it from the filter.

Email the dashboard to managers every Monday at 08:00, before the weekly review.

## Goals

Create one quarterly revenue goal per seller, 2026Q4, from [goals_2026Q4.csv](goals_2026Q4.csv). Goals attach to HubSpot users, so in the test account only one seller can have a real one. Enter the total on that user and say so in the screenshot caption.

## Forecast categories

| Stage | Category |
|---|---|
| Discovery, Solution Fit | Pipeline |
| Proposal | Best case |
| Negotiation | Commit |
| Closed Won | Closed won |
| Closed Lost | Not forecasted |

Set these to update automatically with the stage. Let managers, not sellers, override a category.
