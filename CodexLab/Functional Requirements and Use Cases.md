# Functional requirements and use cases — Task Tracker API

> Update after validation: FR-03, FR-04, FR-05 and FR-09 have been implemented and verified by the automated API tests. References below to defects describe the original baseline.

Source baseline: `app/main.py`, `app/schemas.py`, `app/service.py`, `app/store.py`, `data/tasks.json`, and the lab README, reviewed 2026-12-14. Requirements below describe the intended API unless marked current behavior. The README explicitly calls out the filter and completion defects and describes search as a feature to add. These are specifications derived from the code and lab instructions, not stakeholder-approved requirements.

## Functional requirements

| ID | Requirement | Source / implementation status |
|---|---|---|
| FR-01 | GET /health returns HTTP 200 and `{"status":"ok"}`. | main.py; implemented |
| FR-02 | GET /tasks without filters returns all stored tasks as a JSON array, including an empty array when no data file exists. | main.py, store.py; implemented |
| FR-03 | GET /tasks accepts optional status `open` or `done` and returns only tasks with that status; other values fail validation. | README, schemas.py; **defect:** service compares with literal `status` |
| FR-04 | GET /tasks accepts optional nonempty `q` and matches a substring in title or description, case-insensitively. | README and main.py; **not implemented** in service |
| FR-05 | When both status and q are supplied, return only records satisfying both filters. | README; **not implemented** |
| FR-06 | GET /tasks/{task_id} returns the matching task or 404 `Task not found`; non-integer IDs fail validation. | main.py, service.py; implemented |
| FR-07 | POST /tasks creates and persists a task, returning HTTP 201 and the complete task. Title is required and 3–80 characters; description defaults to empty and has a 200-character maximum; priority is low, medium, or high and defaults to medium. | schemas.py, service.py; implemented |
| FR-08 | A created task receives max existing ID plus one (or 1 for an empty store), status open, UTC creation time, and null completion time. Existing records remain present. | service.py, store.py; implemented |
| FR-09 | POST /tasks/{task_id}/complete returns the task with status done and a UTC completion timestamp, and persists the result for later reads. Unknown integer ID returns 404. | README, service.py; **defect:** updated copy is not saved |
| FR-10 | Task responses contain id, title, description, status, priority, created_at, and completed_at with types defined in Task. | schemas.py; implemented via response models |
| FR-11 | Records are read from and written to local `data/tasks.json`; missing file reads as an empty list. | store.py; implemented; write requires existing parent directory |

Validation notes: HTTP 422 is FastAPI's default request validation response. Lengths count characters, not trimmed text; the code does not reject whitespace-only titles of sufficient length. Extra request fields are ignored by the default Pydantic configuration. Repeated completion timestamp semantics, concurrent access, authentication, deletion, updates, pagination, sorting, and recovery from invalid JSON are not specified; do not infer support.

## Use cases

| ID | Actor / goal | Preconditions | Main flow | Alternate / outcome |
|---|---|---|---|---|
| UC-01 | API consumer checks service | Service running | GET /health; receive status ok | No dependency or storage health is checked. |
| UC-02 | Consumer finds tasks | Service running; records may exist | GET /tasks with zero or both optional filters; receive matching array | Invalid status or empty q: 422; no matches: 200 and []. Current defects prevent correct filtered results. |
| UC-03 | Consumer retrieves a task | Task ID known | GET /tasks/{id}; receive task | Unknown integer: 404; malformed ID: 422. |
| UC-04 | Consumer creates a task | Data directory writable | POST valid title and optional description/priority; service generates metadata, saves, returns 201 | Invalid body: 422 and no creation; storage error is not handled explicitly. |
| UC-05 | Consumer completes a task | Task exists and data directory writable | POST /tasks/{id}/complete; receive done task; subsequent GET shows persisted completion | Unknown ID: 404; malformed ID: 422. Current implementation does not persist completion. |
