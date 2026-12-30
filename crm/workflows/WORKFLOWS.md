# The five workflows

These are build sheets: what to click together in HubSpot under **Automation > Workflows**. The logic behind each one was checked in a small Python simulation ([logic_test_results.csv](logic_test_results.csv)). **None has run in HubSpot yet**, so the last column of that file still says "not run".

"Assigned seller" is used where a live company would use **Deal owner** or **Contact owner**. See workflow 1 for why.

## 1. Lead routing

| | |
|---|---|
| Based on | Contact |
| Starts when | Lifecycle stage is Lead, and Assigned seller is unknown, and Routing status is unknown |
| Re-enrollment | On, when Lifecycle stage changes to Lead |

1. Branch on **Segment**: SMB, Mid-Market, Enterprise, none met.
2. In each segment branch, choose the seller:
   - **Live company:** action *Rotate record to owner*, with that segment's team. This needs a [paid Sales or Service Hub seat for every seller](https://knowledge.hubspot.com/workflows/assign-and-rotate-record-owners-using-workflows).
   - **Test account:** branch on *Random distribution by percentage*, 25% for each of the four sellers, and set Assigned seller in each branch. The 12 sellers are fictional and have no seats. The split is random, so expect roughly even numbers, not exactly even.
3. Set Routing status to Routed.
4. Create a task for the seller, due the same day: "First contact".
5. In the none-met branch, set Routing status to Needs review and create a task for Sales Operations: "Set the segment, then clear Routing status".

## 2. Stale-deal alert

| | |
|---|---|
| Based on | Deal |
| Starts when | Stage is any open stage, and last activity is more than 21 days ago (or there has been no activity and the deal was created more than 21 days ago) |
| Re-enrollment | On, when last activity changes |

1. Set Activity check to Needs seller.
2. Create a task for the seller, due in 2 days: "Contact the buyer, or close the deal".
3. Wait 3 days.
4. If the deal is still open with no new activity, set Activity check to Needs manager and notify the manager.
5. Otherwise set Activity check to Clean.

The alert starts at 21 days because a deal fails the hygiene rule at 30. The seller gets nine days to act first.

HubSpot fills its own last-activity date from logged calls, emails and meetings, so the import cannot set it. Imported deals carry the real date in *Last activity (source)*. The start rule must check both and use the later one.

## 3. Missing-field task

| | |
|---|---|
| Based on | Deal |
| Starts when | Stage is any open stage, and any of these is unknown: Assigned seller, Amount, Close date, Product, Lead source, associated contact |
| Re-enrollment | On, when any of those fields changes |

1. Set Field check to Needs seller.
2. Create a task due in 1 day. It goes to the seller, or to Sales Operations if the seller is what is missing.
3. Wait 2 days.
4. If anything is still missing, set Field check to Needs manager and notify the manager.
5. Otherwise set Field check to Clean.

An amount of 0 counts as missing, so add "Amount is equal to 0" to the start rule.

## 4. Stage-change handoff

| | |
|---|---|
| Based on | Deal |
| Starts when | Stage is Closed Won, and Handoff done is unknown |
| Re-enrollment | Off |

1. Set the company's Lifecycle stage to Customer.
2. Set Handoff done to Yes.
3. If the deal has a contact, create a task for Customer Success, due in 5 days: "Book the kickoff". Put product, amount and contact in the task text.
4. If it has no contact, create a task for the seller: "Add the main contact, then hand over".

## 5. Closed-lost reason

| | |
|---|---|
| Based on | Deal |
| Starts when | Stage is Closed Lost |
| Re-enrollment | On, when the stage changes to Closed Lost |

1. If Lost reason is unknown, create a task for the seller: "Choose a lost reason", then wait 1 day.
2. If the deal has been reopened, stop.
3. If Lost reason is still unknown, notify the manager and stop.
4. If the reason is No decision or Timing, wait 90 days. If the deal is still lost, create a task: "Check whether the buyer is ready".

Lost reason is also required by the stage itself. This workflow catches what that misses, because [records changed by a workflow or through the API can bypass pipeline rules](https://knowledge.hubspot.com/object-settings/set-up-pipeline-rules).

## How to test each one in HubSpot

1. Turn the workflow on with "enroll existing records" set to **No**.
2. Create one test record per scenario in logic_test_results.csv. Start its name with `TEST`.
3. For waits, use the workflow's **Test** option or shorten the wait to 5 minutes. Put the real wait back afterwards.
4. Open the record and compare its tasks and field values with "actions produced".
5. Record the date, the result and a screenshot in the "HubSpot test" column.
6. Delete the `TEST` records.
