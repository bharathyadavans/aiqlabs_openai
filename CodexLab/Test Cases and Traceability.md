# Test cases and requirements traceability — Task Tracker API

> Update after validation: the automated tests in `test_task_api.py` cover representative cases and pass. Historical known-gap labels refer to the original baseline, not the current implementation; the complete manual matrix has not been executed.

## Execution guidance

These are designed test cases, not execution results. Expected results describe intended behavior; cases marked **known gap** should expose the starter defects. Use an isolated temporary JSON file with an existing writable parent directory, reset before each case, and point `app.store.DATA_FILE` to it. Do not overwrite the repository sample data. Capture HTTP status, body and disk content; compare timestamps as UTC datetimes within the request interval, not exact strings. Run persistence checks with a fresh request and, where indicated, a restarted app. Validation errors should be HTTP 422; avoid depending on exact error-message formatting.

Baseline fixture: ID 1 `Alpha launch` / `Release PLAN` / open / high; ID 2 `Beta report` / `alpha archive` / done / low; ID 3 `Gamma plan` / empty description / open / medium. All have valid timestamps, with completed_at null for open records and non-null for done. Unless a case states otherwise, reset to this fixture. IDs in expected list results refer to this fixture. Requests use JSON content type. Create and completion tests are isolated. Tests assume normal sequential requests; concurrency expectations are not specified.

## Cases

| ID | Scenario / request or setup | Expected result | Type / requirement |
|---|---|---|---|
| TC-01 | GET /health | 200, exactly status ok | Positive; FR-01 |
| TC-02 | GET /tasks; then repeat with empty array and missing data file | 200 IDs 1,2,3; empty array for each empty/missing case | Positive/boundary; FR-02, FR-11 |
| TC-03 | GET /tasks?status=open; repeat status=done | 200 IDs 1,3; then ID 2 | Positive, **known gap**; FR-03 |
| TC-04 | GET /tasks?status=OPEN; repeat status=invalid and status= (empty) | 422 each; store unchanged | Negative; FR-03 |
| TC-05 | GET /tasks?q=alpha; repeat q=ALPHA | 200 IDs 1,2 each; title and description matched case-insensitively | Positive, **known gap**; FR-04 |
| TC-06 | GET /tasks?q=lan; repeat q=archive; repeat q=missing | 200 IDs 1,3; ID 2; [] respectively; substring search | Positive/negative; FR-04 |
| TC-07 | GET /tasks?q= | 422 | Negative; FR-04 |
| TC-08 | GET /tasks?status=open&q=alpha; repeat status=done&q=ALPHA; repeat status=done&q=plan | 200 ID 1; ID 2; [] respectively | Combination, **known gap**; FR-05 |
| TC-09 | GET /tasks?status=invalid&q=alpha; repeat status=open&q= | 422 for each invalid parameter combination | Negative; FR-03, FR-04, FR-05 |
| TC-10 | GET /tasks/1; repeat /tasks/2 and /tasks/3 | 200 matching full record for each status/priority combination | Positive; FR-06, FR-10 |
| TC-11 | GET /tasks/999, /tasks/0, /tasks/-1 | 404 with detail `Task not found` for each absent integer | Negative; FR-06 |
| TC-12 | GET /tasks/abc and /tasks/1.5 | 422 each | Negative; FR-06 |
| TC-13 | POST /tasks with `{"title":"New task"}` | 201; ID 4; description empty, priority medium, status open, completed_at null, UTC created_at; GET /tasks/4 and disk show same task; original records preserved | Positive; FR-07, FR-08, FR-10, FR-11 |
| TC-14 | Create with title exactly 3 chars, description exactly 200 chars, priority low | 201, supplied values preserved | Boundary/combination; FR-07, FR-10 |
| TC-15 | Create with title exactly 80 chars, description empty, priority high | 201, supplied values preserved | Boundary/combination; FR-07, FR-10 |
| TC-16 | Create with title length 2, 81, missing, null, and number, in separate requests | 422 each; no new record | Negative/boundary; FR-07 |
| TC-17 | Create valid title with description length 201, null, or number, in separate requests | 422 each; no new record | Negative/boundary; FR-07 |
| TC-18 | Create valid title with priority `urgent`, `HIGH`, null, and number, separately | 422 each; no new record | Negative; FR-07 |
| TC-19 | Create with title `   `, description omitted, priority medium | 201; whitespace title preserved: current length validation does not trim | Boundary; FR-07 |
| TC-20 | Create with valid title and unknown field `extra`; repeat with omitted body, malformed JSON, and JSON array | First 201 and extra ignored; others 422; no records created by invalid requests | Positive/negative; FR-07 |
| TC-21 | With empty store create valid task; then with fixture IDs 1,2,3 create two tasks sequentially | First ID 1; fixture sequence IDs 4 then 5, both persist | Boundary; FR-08, FR-11 |
| TC-22 | POST /tasks/1/complete, then GET /tasks/1 and inspect file; restart and GET again | 200 done and non-null UTC completed_at; later reads and disk retain same completion; other tasks unchanged | Positive, **known gap**; FR-09, FR-11 |
| TC-23 | POST /tasks/999/complete, /tasks/0/complete, /tasks/-1/complete | 404 `Task not found`; store unchanged | Negative; FR-09 |
| TC-24 | POST /tasks/abc/complete and /tasks/1.5/complete | 422 each; store unchanged | Negative; FR-09 |
| TC-25 | Complete already-done ID 2 | 200 done with non-null completion timestamp; later GET remains done. Whether timestamp changes requires product decision. | Boundary, **known gap for persistence of returned timestamp**; FR-09 |
| TC-26 | Complete ID 1, then GET /tasks?status=done&q=alpha | 200 includes IDs 1 and 2 after completion is persisted | Cross-operation, **known gap**; FR-03, FR-04, FR-05, FR-09 |
| TC-27 | Inspect response fields/types for list, retrieve, create and complete | Each task has all seven fields with valid enums and datetimes; completed_at nullable | Contract; FR-10 |

## Requirement-to-test traceability

| Requirement | Test cases |
|---|---|
| FR-01 | TC-01 |
| FR-02 | TC-02 |
| FR-03 | TC-03, TC-04, TC-09, TC-26 |
| FR-04 | TC-05, TC-06, TC-07, TC-09, TC-26 |
| FR-05 | TC-08, TC-09, TC-26 |
| FR-06 | TC-10, TC-11, TC-12 |
| FR-07 | TC-13–TC-20 |
| FR-08 | TC-13, TC-21 |
| FR-09 | TC-22–TC-26 |
| FR-10 | TC-10, TC-13–TC-15, TC-27 |
| FR-11 | TC-02, TC-13, TC-21, TC-22 |

No tests are asserted for undefined behavior such as concurrent writes, authorization, invalid persisted JSON, or preserving timestamps on repeated completion; these need explicit requirements before acceptance criteria can be set.
