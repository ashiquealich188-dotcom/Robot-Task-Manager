# Robot Task Manager

A small full-stack app for queuing and tracking robot tasks: a REST API in Python, SQLite storage and a browser dashboard. No third-party packages.

## Run

```bash
python3 app.py          # then open http://127.0.0.1:8000
python3 -m unittest -v  # run tests
```

## API

| Method | Path | Body |
|---|---|---|
| GET | `/api/tasks` | |
| GET | `/api/tasks/{id}` | |
| POST | `/api/tasks` | `{"robot": "AMR-01", "action": "Move pallet", "priority": 2}` |
| PATCH | `/api/tasks/{id}` | `{"status": "running"}` |
| DELETE | `/api/tasks/{id}` | |

Status flow: `queued → running → done`. A queued or running task can become `failed`, and a failed task can be queued again.

## Design choices

- Status changes are validated on the server, so a client cannot skip steps.
- SQL queries are parameterised; the UI renders text safely.

## Limitations and next steps

Local learning project with no authentication. Next: user login, Docker, and a framework such as FastAPI.
