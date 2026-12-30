# Live-quarter releases

Released 2026-12-30, after the 2026Q4 week-4 forecast was saved (md5 cadee6f9c1).

Each folder is a complete copy of every table as it stood on that date, same schema as `data/`. Use one folder at a time; do not add them together.

| Folder | As of |
|---|---|
| week05 | 2026-11-04 |
| week06 | 2026-11-11 |
| final | 2026-12-31, simulated quarter end |

The main analysis stays on `data/` (as of 2026-10-28). To load a release, copy `schema.sql` and `load.sql` into its folder and run `load.sql` in a separate database. `reconcile.sql` is written for the 2026-10-28 date.
