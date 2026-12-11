# ClassNotes: Student Note Capture & AI Organizer

## 1. Project Overview & Repository Link

I built ClassNotes to help a student capture unstructured class notes quickly, save them, and turn them into organized study material. In Sprint 3, the browser talks to a Flask REST API that stores sessions in SQLite and can request one structured AI draft for review. I can edit the draft before saving it with the original notes.

- Repository: [devinthms/SSW215-DThomas](https://github.com/devinthms/SSW215-DThomas)
- Live app: [https://ssw215-dthomas-1.onrender.com/](https://ssw215-dthomas-1.onrender.com/)

## 2. System Architecture & Tech Stack

```text
HTML + CSS + JavaScript
        │ fetch() REST requests
        ▼
Flask routes ───────► SQLite: note_sessions
        │               id, title, raw_notes, status,
        │               organized_json, created_at, updated_at
        ▼
OpenAI Responses API: gpt-4o-mini
        │ structured response
        ▼
Pydantic: OrganizedNotes
summary, key_points, questions, follow_up_items
```

The browser sends notes to Flask; Flask validates requests and reads or writes the database. The AI response is validated by a strict Pydantic model. The route and database setup are in [backend/app.py](./backend/app.py) and [backend/schema.sql](./backend/schema.sql); the model integration and response schema are in [backend/services/ai_service.py](./backend/services/ai_service.py) and [backend/schemas/organized_notes.py](./backend/schemas/organized_notes.py). The live app runs on Render with Waitress. Invalid input returns 400, a missing session returns 404, a missing API key returns 503, an AI provider failure returns 502, and unexpected errors return 500.

## 3. Key Features & API Summary

I can create, reopen, edit, organize, and delete note sessions. AI organization first appears as an editable preview; saving sends the organized content with the raw notes. A rule-based organizer route is also retained for compatibility.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/sessions` | List saved sessions |
| `POST` | `/api/sessions` | Create a session |
| `GET` | `/api/sessions/<id>` | Read one session |
| `PUT` | `/api/sessions/<id>` | Update a session |
| `DELETE` | `/api/sessions/<id>` | Delete a session |
| `POST` | `/api/sessions/<id>/organize` | Organize with the rule-based classifier |
| `POST` | `/api/ai/organize` | Return a structured AI preview |

## 4. How to Run Locally

From PowerShell, clone the repository and create an environment using the tested Python 3.14 release:

```powershell
git clone https://github.com/devinthms/SSW215-DThomas.git
Set-Location 'SSW215-DThomas\project\sprint 3'
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

The app loads `.env` from the repository root, not from the Sprint 3 folder. Create it from the root example if it does not exist, then add the key locally:

```powershell
if (-not (Test-Path ..\..\.env)) { Copy-Item ..\..\.env.example ..\..\.env }
notepad ..\..\.env
```

SQLite initializes automatically when the app starts: it creates `backend\notes.db` and applies `backend\schema.sql`. Run the app and tests with:

```powershell
python -m pytest backend\tests -v
python backend\app.py
Then open http://127.0.0.1:5000 in a browser.
```

The tests mock the OpenAI client and use temporary databases, so they run without an API key or live AI request. The deployed app uses a local SQLite file; on Render's free tier that file is temporary, so saved data may be lost when the service restarts or redeploys.

## 5. AI-Assisted Engineering Reflection

**What worked well.** I used AI assistance to build a single-request organizer with a defined output shape. Pydantic catches missing or invalid fields, and the editable preview lets me correct a suggestion before saving it.

**What AI got wrong and how I caught it.** I got a 50x server error and the AI overview stopped working because the app was configured with the wrong model. Git history records the correction in commit `a1eff66`: it changes the model from `gpt-4.1-mini` to `gpt-4o-mini` and adds safer provider-failure logging. I traced the failure to that model setting rather than treating the error as a frontend problem.

**How the project changed since Sprint 1.** Sprint 1 was a browser-only prototype with a simulated, rule-based organizer and no backend, database, or external API calls. Sprint 3 keeps the capture-and-review workflow but adds Flask REST endpoints, SQLite persistence, and one real AI organization request.
