# SQL analysis and dashboard

Simulated company, generated data. Dashboard: https://claude.ai/artifact/CoWWGLTUJ5vd7rexQVxMvt (private until shared)

- `FINDINGS.md`: why Q3 2026 missed target, with evidence and size, plus the lead source ranking
- `RECRUITMENT_NOTE.md`: seller hiring case note
- `sql/`: run `00` to `11` in order against the loaded `revops` database (PostgreSQL 14+). `01` to `10` create views in a schema called `analysis`. Run `11` from inside `tableau/`, because it writes the CSVs there
- `python/size_causes.py`: sizes each cause (needs pandas, scipy, psycopg2)
- `tableau/`: CSVs for Tableau and `VIEW_SPECS.md`
- `dashboard/page.html`: source of the web dashboard page
