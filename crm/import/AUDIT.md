# Import audit

The raw import had 300 rows, and 107 of them (35.7%) failed at least one hygiene check. After the cleanup there are 276 deals, and 12 (4.3%) still fail. **That misses the 2% target.** The remaining 12 need their seller, because no record says what the right answer is.

## Before and after

| Check | Rows failing before | Deals failing after |
|---|---|---|
| Duplicate of another open deal | 24 | 0 |
| No owner, or owner has left | 30 | 0 |
| No amount, or zero | 16 | 0 |
| Close date missing or in the past | 32 | 9 |
| Stage missing or not in the pipeline | 17 | 0 |
| No activity in the last 30 days | 3 | 3 |
| **Fails at least one** | **107 of 300** | **12 of 276** |

A row can fail more than one check. The duplicate count is the extra copies, not both rows of each pair. A deal less than 30 days old with no activity does not fail, because it has not yet had 30 days. There are 22 of those.

To get under 2%, at least 7 of the 12 must be fixed or closed. The list is in [seller_action_list.csv](seller_action_list.csv).

## How it was done

1. **Detect** using only the import file and the seller list. This found 184 problems on 148 rows, including formatting problems that break no hygiene check.
2. **Fix from the file** where the file holds the answer: 87 fixes. Examples are US-format dates, `$8,200` stored as text, and values copied from a row's own duplicate.
3. **Look up the rest** in the source system by deal ID: 88 fixes.
4. **Leave what neither can answer** for the seller: 9 past close dates. Three quiet deals join them on the list.

Every change is in [audit_log.csv](audit_log.csv) with its before value, after value and where the fix came from.

## Do not map old stage names by eye

Sixteen rows had a stage name that is not in the pipeline, such as "contract sent" or "Demo". The obvious mapping is "contract sent" to Negotiation and "Demo" to Solution Fit. Checked against the source system, **the obvious mapping was right for only 5 of 16**. Four of the five "contract sent" deals were really in Discovery or Solution Fit. Mapping by name would have put early deals into the Commit forecast.

## How complete it was

The errors were planted by the script that generated the data. Its answer key stayed sealed until this log was saved, and was then used to score it ([audit_score.csv](audit_score.csv)). All 175 planted errors were found. The 9 extra flags are close dates that really are past in the source system.

Read that score with care. Clean source tables were available for reference, so it shows the checks are complete for this file. It does not show how the audit would do on a file with nothing to compare against.
