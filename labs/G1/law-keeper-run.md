# Recorded review: `law-keeper` on the first build

Reference answer for catch-up. Your Copilot answer will differ in wording; what must match is the two `breaks` rows.
This table was written by the course author from the code and the laws (it is not a captured Copilot session) in the format the agent file prescribes.
Mode: custom agent `law-keeper` (read-only). Input: `parts/appeals/src/claims_appeals/decide.py`.

| file | function | law | verdict | evidence |
|---|---|---|---|---|
| parts/appeals/src/claims_appeals/decide.py | `decide` (window test) | APL-1 | **breaks** | `if waited >= WINDOW_DAYS` (decide.py:58) dismisses day 180. APL-1 Yes: decision 2026-11-10, filed 2027-05-09 (day 180) is considered. Needs `>`. Only `acceptance/test_appeals.py::test_apl1_window_boundary` proves it; the service's own tests never use day 180 or 181. |
| parts/appeals/src/claims_appeals/decide.py | `decide` (denial and evidence rules) | APL-2 | holds | `test_apl2_decision_table`; the evidence field comes from `appealable_laws.csv`. |
| parts/appeals/src/claims_appeals/decide.py | `AppealService.submit` | APL-3 | **breaks** | `self.decisions[...]` (decide.py:94) is written and never read; a second submit of the same appeal ID adds `net_cents` again. APL-3 No: two decisions for one appeal ID totalling +29600. Proven only by `test_apl3_overturn_is_idempotent_and_balanced`; no own test submits twice. |
| parts/appeals/src/claims_appeals/cli.py | `main` | APL-3, S-4 | unproven | Duplicate appeal `APL-2027-0001` in `data/fixtures/appeals.jsonl` goes through `submit`; no test pins the CLI output. |

No edits under `contracts/`, `data/` or `acceptance/`; no copied claim IDs; no floating-point money.
Open question, not a finding: APL-2 says non-appealable laws are dismissed, its No example says upheld. The code dismisses; no test pins it.
