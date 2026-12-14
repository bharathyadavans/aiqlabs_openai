# High-level design — Task Tracker API

> Update after validation: status filtering, search and completion persistence are implemented. Task operations are serialized within one application process; the JSON store does not coordinate multiple processes. References below to missing features describe the original baseline.

## Scope and context

A synchronous FastAPI service exposes a small task management API backed by a local JSON file. Consumers send HTTP/JSON requests. This is a lab implementation, not a distributed or production-ready storage design.

```mermaid
flowchart LR
 C[API consumer] -->|HTTP JSON| A[FastAPI routes: main.py]
 A -->|validation and response models| P[Pydantic schemas: schemas.py]
 A --> S[Task service: service.py]
 S --> D[JSON store: store.py]
 D --> F[(data/tasks.json)]
```

## Components and responsibilities

| Component | Responsibility |
|---|---|
| API layer | Health, list, retrieve, create, and complete routes; parameter parsing, HTTP status codes and response validation. |
| Schema layer | Task and creation models; status and priority enums; field length constraints and defaults. |
| Service | Load records, filter or find them, build task metadata and coordinate persistence. Search and correct status filtering are intended but currently defective or absent. |
| Store | Read a JSON array, treat an absent file as empty, write the full array, and calculate max ID + 1. |

## Interfaces and flow

| Method and path | Input | Successful response | Other expected response |
|---|---|---|---|
| GET /health | None | 200 `{"status":"ok"}` | — |
| GET /tasks | Optional status and q | 200 array of tasks | 422 invalid status or empty q |
| GET /tasks/{task_id} | Integer ID | 200 task | 404 absent; 422 non-integer |
| POST /tasks | JSON TaskCreate | 201 created task | 422 invalid body |
| POST /tasks/{task_id}/complete | Integer ID | 200 completed task | 404 absent; 422 non-integer |

List reads the file and applies intended status and search predicates. Retrieve reads and finds an ID. Create validates, loads, assigns the next ID and UTC time, appends and rewrites the file. Complete is intended to update the record, save the list and return it; the current code updates only a copy and returns without writing. Responses are validated using Task models. The endpoint description for q is present, but its service implementation is absent.

## Data model

`Task`: integer `id`; string `title` and `description`; `status` (`open`, `done`); `priority` (`low`, `medium`, `high`); datetime `created_at`; nullable datetime `completed_at`. `TaskCreate`: title length 3–80, description length 0–200 default empty, priority default medium. Server-created timestamps are UTC. Existing persisted records must conform to the response schema.

## Design constraints and risks

- File writes replace the entire JSON document; there is no locking, atomic replacement, or concurrency control. Parallel requests can lose updates or cause duplicate IDs.
- Missing data file is treated as an empty store; missing directory, invalid JSON, I/O failure, and invalid stored records are not explicitly handled. Health only indicates that the application responds.
- No application authentication, authorization, deletion, update, pagination, sorting or audit history is implemented. Deployment, backup, performance, and availability requirements are not defined.
- Repeat completion and timestamp preservation are unspecified. Current response regenerates a timestamp, but does not save it.
- The HTML lab companion is outside the task API design; the requirements and tests cover the Python task service.
