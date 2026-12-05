# DevTrack

A minimal Django backend API for tracking engineering issues (a stripped-down GitHub Issues). Data is modelled with plain Python OOP classes and stored in two JSON files (`issues.json`, `reporters.json`) — no database models.

## Project structure

```
devtrack/
├── manage.py
├── issues.json            # issue storage
├── reporters.json         # reporter storage
├── devtrack/
│   ├── settings.py        # 'issues' registered in INSTALLED_APPS
│   └── urls.py            # includes issues.urls under /api/
└── issues/
    ├── models.py          # OOP classes: BaseEntity, Reporter, Issue, CriticalIssue, LowPriorityIssue
    ├── views.py           # request handling + JSON file read/write
    ├── urls.py
    └── tests.py
```

## How to run

```bash
# 1. (optional) create a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 2. install dependencies
pip install -r requirements.txt

# 3. start the server
python manage.py runserver
```

The API is now at `http://127.0.0.1:8000/api/`. Run the tests with `python manage.py test`.

## Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/reporters/` | Create a reporter |
| GET | `/api/reporters/` | List all reporters |
| GET | `/api/reporters/?id=1` | Get one reporter by ID (404 if missing) |
| POST | `/api/issues/` | Create an issue (response includes a `message` from `describe()`) |
| GET | `/api/issues/` | List all issues |
| GET | `/api/issues/?id=1` | Get one issue by ID (404 if missing) |
| GET | `/api/issues/?status=open` | List issues filtered by status |

Valid `status`: `open`, `in_progress`, `resolved`, `closed`
Valid `priority`: `low`, `medium`, `high`, `critical`

If `id` is omitted on POST, the next free ID is assigned automatically. `status` defaults to `open`.

### Postman test requests

Set body to **raw → JSON**.

**1. Create reporter** — `POST /api/reporters/`
```json
{ "id": 1, "name": "Asha Rao", "email": "asha@example.com", "team": "backend" }
```
→ `201 Created`

**2. Create critical issue** — `POST /api/issues/`
```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1
}
```
→ `201 Created`, includes `"message": "[URGENT] Login button not working on mobile — needs immediate attention"`

**3. Create low / medium / high issue** — same body with `"id": 2` and `"priority": "low"` (`LowPriorityIssue` message) or `"medium"` / `"high"` (base `Issue` message).

**4. Validation failure** — `POST /api/issues/` with `"title": ""`
→ `400 {"error": "Title cannot be empty"}`
Other 400 cases: invalid `status` / `priority`, non-integer `id`, malformed JSON, duplicate ID.

**5. Not found**
- `GET /api/issues/?id=999` → `404 {"error": "Issue not found"}`
- `GET /api/reporters/?id=999` → `404 {"error": "Reporter not found"}`
- `POST /api/issues/` with an unknown `reporter_id` → `404 {"error": "Reporter not found"}`

**6. Read endpoints**
- `GET /api/reporters/`, `GET /api/reporters/?id=1`
- `GET /api/issues/`, `GET /api/issues/?id=1`, `GET /api/issues/?status=open`

### Postman screenshots

_Add at least one success and one failure screenshot here._

## OOP design

- `BaseEntity` (abstract): declares abstract `validate()` and provides a shared `to_dict()`.
- `Reporter` and `Issue` inherit from `BaseEntity` and implement their own `validate()`.
- `CriticalIssue` and `LowPriorityIssue` subclass `Issue` and override `describe()` (method overriding). `POST /api/issues/` picks the class by `priority` (medium/high use the base `Issue`), calls `validate()`, then returns `to_dict()` plus `describe()` as `message`.

## Design decision

**Issue stores `reporter_id`; the Reporter does not store a list of issues.** This models the 1:many relationship the way a foreign key works: the "many" side holds the reference. It avoids keeping two JSON files in sync, so creating an issue only writes to `issues.json`, and a reporter's issues can be found by filtering on `reporter_id`. The view also checks that the referenced reporter exists before saving.

### TEST SAMPLES (TESTED LOCALLY)

1. ```curl -X POST 'http://127.0.0.1:8000/api/reporters/' -H 'Content-Type: application/json' -d '{"id":2,"name":"Ravi Kumar","email":"ravi@example.com","team":"frontend"}'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/4ec299c6-476d-4903-9d63-266a1c0ae9ff" />


2. ```curl -X GET 'http://127.0.0.1:8000/api/reporters/'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/4b5c8915-e0ef-4b4b-90e7-002a263bb474" />


3. ```curl -X POST 'http://127.0.0.1:8000/api/issues/' -H 'Content-Type: application/json' -d '{"id":1,"title":"Login button not working on mobile","description":"Users on iOS 17 cannot tap the login button","status":"open","priority":"critical","reporter_id":1}'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/ed4da221-6193-48ee-94b6-9fe304eabdfc" />


4. ```curl -X POST 'http://127.0.0.1:8000/api/issues/' -H 'Content-Type: application/json' -d '{"id":2,"title":"Typo in footer","description":"Copyright year is wrong","status":"open","priority":"low","reporter_id":2}'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/d5f8d163-26cb-4ea8-815b-4cd422ca5490" />


5. ```curl -X GET 'http://127.0.0.1:8000/api/issues/'```
<img width="1000" height="500" alt="image" src="https://github.com/user-attachments/assets/ab56f113-95d0-4367-8897-3388a5f32506" />


6. ```curl -X POST 'http://127.0.0.1:8000/api/issues/' -H 'Content-Type: application/json' -d '{"id":4,"title":"","description":"x","status":"open","priority":"low","reporter_id":1}'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/5973514b-0c88-4f8f-9367-d311e12d17a9" />


7. ```curl -X POST 'http://127.0.0.1:8000/api/issues/' -H 'Content-Type: application/json' -d '{"id":4,"title":"x","description":"x","status":"open","priority":"urgent","reporter_id":1}'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/3e7ded40-0cef-4dd1-852a-42d54e6f95e8" />


8. ```curl -X GET 'http://127.0.0.1:8000/api/issues/?status=bogus'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/dace6083-f53d-4ab9-bd83-b9584bc31cc6" />


9. ```curl -X GET 'http://127.0.0.1:8000/api/reporters/?id=99'```
<img width="1000" height="400" alt="image" src="https://github.com/user-attachments/assets/29627853-932b-4ceb-9b33-ebe778dc7fc6" />


