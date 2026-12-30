# The five workflows

**All five are live in the HubSpot test account, and all 23 test scenarios pass there (30 December 2026 UTC).** Results are in [logic_test_results.csv](logic_test_results.csv). [hubspot_workflows.py](../scripts/hubspot_workflows.py) builds and publishes them, and [hubspot_workflow_tests.py](../scripts/hubspot_workflow_tests.py) runs the scenarios.

![Workflow 4 in HubSpot](../screenshots/3_workflow_4_in_hubspot.jpg)

## What testing in HubSpot found

The logic had already passed 23 of 23 in Python. The first round in HubSpot passed 22.

| Finding | What was done |
|---|---|
| A deal at exactly 21 days was flagged as stale. HubSpot stores date fields at midnight UTC and the rule compared them in US Eastern time | Rule now uses UTC. The six stale-deal scenarios were rerun and pass |
| The first step of workflow 4 changed nothing. HubSpot's own lifecycle sync had already set the company to Customer | Step kept as a backup in case someone turns the sync off. The tests do not prove that it works by itself |

## Limits to know

- **They act only on records added after the import.** Every start rule also needs *Tallowmere ID is unknown*. HubSpot uses today's date and the data stops in October 2026, so without this most imported deals would be flagged. A live company would remove it.
- **Tests used 4-minute waits.** The published versions use the real waits below. Those have not run to the end.
- **Every task and alert goes to the one real user.** The task title says who it is meant for.
- **Task text is fixed.** It lists the fields to check, not the ones that are missing.
- The scripts use a beta version of HubSpot's workflows API, so they may need changes later.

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
| Starts when | Stage is any open stage, and the last contact is more than 21 days ago (or there has been none and the deal was created more than 21 days ago) |
| Re-enrollment | On, each time the deal meets the rule again |

1. Set Activity check to Needs seller.
2. Create a task for the seller, due in 2 days: "Contact the buyer, or close the deal".
3. Wait 3 days.
4. If the deal is still open with no new activity, set Activity check to Needs manager and notify the manager.
5. Otherwise set Activity check to Clean.

The alert starts at 21 days because a deal fails the hygiene rule at 30. The seller gets nine days to act first.

HubSpot fills its own *Last contacted* date from logged calls, emails and meetings, so the import cannot set it. Imported deals carry the real date in *Last activity (source)*. The start rule must check both and use the later one.

## 3. Missing-field task

| | |
|---|---|
| Based on | Deal |
| Starts when | Stage is any open stage, and any of these is unknown: Assigned seller, Amount, Close date, Product, Lead source, associated contact |
| Re-enrollment | On, each time the deal meets the rule again |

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

## How to test them again

```
python3 hubspot_workflows.py build --waits test
python3 hubspot_workflows.py publish
python3 hubspot_workflow_tests.py create     # then, within 4 minutes:
python3 hubspot_workflow_tests.py edit       # wait until 5 minutes after create
python3 hubspot_workflow_tests.py record
python3 hubspot_workflow_tests.py cleanup
python3 hubspot_workflows.py build           # real waits
python3 hubspot_workflows.py publish
```

`cleanup` moves the test records to HubSpot's recycling bin. The manager alert does not change a field, so check it in the workflow's Run History ([example](../screenshots/5_workflow_5_run_TEST_5a.jpg)).
