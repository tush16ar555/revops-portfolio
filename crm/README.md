# CRM build: Tallowmere Systems

*Tallowmere is a fictional company and all of its data is generated.*

**Status: the fields, pipeline, 276 cleaned deals, five workflows, three stage rules, required fields and a hygiene dashboard are live in a HubSpot test account (31 December 2026). Permissions, goals and forecast categories are designed but not set up there.**

In HubSpot, 83 of the 300 raw deals failed a check other than being a duplicate. After the fixes, 12 of 276 do, the same 12 as the audit. Every field on all 276 deals was read back and matches the clean file, and each deal is linked to one company and one contact.

| Raw import | After the fixes |
|---|---|
| ![300 raw deals](screenshots/1_raw_import_300_deals.jpg) | ![276 cleaned deals](screenshots/2_cleaned_pipeline_276_deals.jpg) |

| Part | File | State |
|---|---|---|
| Pipeline, exit criteria, fields, permissions | [design/PIPELINE_AND_PERMISSIONS.md](design/PIPELINE_AND_PERMISSIONS.md) | Live in HubSpot, except permissions and one stage rule, which need more users |
| Import audit: failures down from 35.7% to 4.3% | [import/AUDIT.md](import/AUDIT.md) | Done on the file and in HubSpot. Still above the 2% target until sellers answer 12 deals |
| Five workflows | [workflows/WORKFLOWS.md](workflows/WORKFLOWS.md) | Live in HubSpot. All 23 scenarios pass there, after one fix |
| Hygiene dashboard | [web version](https://claude.ai/artifact/NPEXMkZVjdXyf5tCrWbpRi), [HubSpot settings](dashboard/HUBSPOT_REPORTS.md) | Web version done. HubSpot version live with three of the eight reports |
| Rollout kit | [document](https://claude.ai/artifact/K6bWFWPJL3HEc3QQH7TaFd) | Draft for review |
| Help page | [document](https://claude.ai/artifact/MHS6uiMQM2XZyNenLKFkHa) | Draft for review |

## Run it

```
cd scripts
python3 audit.py            # audits and fixes the import, writes import/
python3 workflow_logic.py   # checks the workflow logic
python3 hubspot_setup.py properties          # dry run: prints the requests
python3 hubspot_setup.py properties --send   # needs HUBSPOT_SERVICE_KEY
```

Then run `pipeline`, `import-messy`, `verify`, `apply-fixes` and `verify`, each with `--send`. Check the result with `python3 hubspot_compare.py`.

Two things to know:

- HubSpot refuses `.example` email addresses. The script adds `.com`, so they become `name@company.example.com`. Those are reserved too, so no real person can receive anything.
- The data stops at 28 October 2026, but HubSpot uses today's date. It marks more deals as overdue than the audit does. The workflows skip imported deals for that reason.

The workflows are built and tested by script too: see [WORKFLOWS.md](workflows/WORKFLOWS.md). Stage rules and required fields were set by hand in HubSpot. The dashboard was built there too.
