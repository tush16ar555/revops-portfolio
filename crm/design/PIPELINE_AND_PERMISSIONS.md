# Pipeline, fields and permissions

Tallowmere Systems is fictional. The machine-readable version of this page is [crm_config.json](../config/crm_config.json), and the setup script reads that file.

## Pipeline: New Business

| Stage | Forecast category | A deal may leave when | Evidence the seller records |
|---|---|---|---|
| Discovery | Pipeline | Need, budget range and contact are confirmed | Need summary, Budget range, a contact on the deal |
| Solution Fit | Pipeline | Demo done, fit confirmed by the buyer | Demo date, Fit confirmed by |
| Proposal | Best case | Written proposal reviewed with the decision maker | Amount, Proposal reviewed date |
| Negotiation | Commit | Terms agreed, contract out | Contract sent date |
| Closed Won | Closed won | Signed | |
| Closed Lost | Not forecasted | | Lost reason |

Exit criteria describe something the **buyer** did, not something the seller hopes. That keeps Commit meaning the same thing for every seller.

Stage probabilities come from this company's own history, not HubSpot's defaults. They are in [stage_probabilities.csv](stage_probabilities.csv).

## Rules on the pipeline

The first three rules are on in the test account ([screenshot](../screenshots/6_pipeline_rules.jpg)). The fourth is not, because it needs a Sales Operations team and the account has one user.

| Rule in HubSpot | Setting | Why |
|---|---|---|
| Limit deal creation to specific stages | Discovery only | Deals created late hide the real sales cycle |
| Restrict deals from skipping stages | All stages | Every deal gets a complete history. Closed Lost is always allowed |
| Restrict deals from moving backwards | All stages | A deal that slips keeps its stage and gets a new close date |
| Control deal editing access | Closed Won: Sales Operations only | Bookings and commission read from these records |

These rules need [Professional or Enterprise](https://knowledge.hubspot.com/object-settings/set-up-pipeline-rules). Super admins, workflows and the API can bypass them. **Import before turning the rules on**, and do not rely on them alone: the weekly hygiene check is the second line.

## Required fields

- **On every open deal:** seller, amount, close date, product, lead source, contact.
- **On leaving a stage:** the evidence in the table above. These are set as required fields on the next stage in the test account ([screenshot](../screenshots/7_required_fields_by_stage.jpg)). HubSpot cannot require a contact this way, so workflow 3 catches a missing one.
- Evidence fields apply only to moves made after launch. Imported deals would otherwise all fail on day one for fields that did not exist.

## Who can do what

This is a design only. The test account has one user, so no permission sets were created.

| | Seller | Team manager | Sales Operations | Leadership |
|---|---|---|---|---|
| View deals, contacts, companies | Everything | Everything | Everything | Everything |
| Edit deals | Own | Team | All | None |
| Delete records | No | No | Yes | No |
| Import or export | No | Export | Both | Export |
| Change amount after Closed Won | No | No | Yes | No |
| Edit pipeline, properties, workflows | No | No | Yes | No |
| Edit Source IDs, Activity check, Field check, Hygiene issues | View | View | Yes | View |

- Sellers can see each other's deals, so they can spot duplicates before creating one.
- Only Sales Operations can delete. Sellers mark duplicates with the request form.
- Field-level limits need [Enterprise](https://knowledge.hubspot.com/account/restrict-view-edit-access-for-properties), and HubSpot says they are not a security control.
- Keep super admins to two people, because super admins bypass every rule above.

## Choices worth questioning

| Choice | Alternative | Why this one |
|---|---|---|
| One pipeline for three segments | One per segment | The stages are the same. Segment is a field, so reports can still split by it |
| Four open stages | Six or more | Each stage has one buyer action behind it |
| Renewals are not in this pipeline | A second pipeline | Bookings here means new business. Customer Success owns renewals |
| Assigned seller as a field | HubSpot owners | Only the test account's real user can be an owner. A live company would use owners |
