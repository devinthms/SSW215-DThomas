# SPEC: Developer Portfolio Welcome Page

## 1. Purpose & Scope
- A personal portfolio welcome page for Devin Thomas, a software engineering student at Stevens Institute of Technology.
- Non-Goals: no multi-page routing; no backend; no contact forms.

## 2. Invariants & Negative Constraints
- All styling MUST reside in `./style.css` (no inline style="..." attributes).
- The page MUST NOT load external CSS frameworks or CDNs (no Bootstrap, no Tailwind).
- The avatar image MUST use the relative path `./assets/avatar.jpg`.
- The layout MUST collapse into a single vertical column on screens narrower than 768px.
- style.css MUST begin with the universal reset: `*, *::before, *::after { box-sizing:
border-box; }`.
- Spacing and font sizes MUST use rem. px MAY be used only for borders.
- Styling MUST use class selectors. ID selectors MUST NOT be used for styling.
- All JavaScript MUST live in ./.js. index.html MUST NOT contain inline onclick
attributes or any <script> block with code inside it.
- app.js MUST be loaded from <head> with <script src="./app.js" defer></script>.
- Showing and hiding MUST be done by adding and removing a CSS class. app.js MUST NOT set
styles directly through .style.
- All project data MUST live in a Python list of dictionaries named projects_db in
app.py. templates/index.html MUST NOT contain a hardcoded project card.
- templates/index.html MUST render one card per project with a {% for %} loop.
- style.css and app.js MUST be linked with url_for('static', filename=...), never with a
plain relative path.
- No Jinja syntax ({{ }} or {% %}) may appear in static/app.js. External script files are
never processed by Flask.
- app.py MUST create the application with app = Flask(__name__), and MUST end with a
block that runs it with debug=True when the file is executed directly.
- The upvote route MUST accept POST only, and MUST declare its id parameter as
<int:project_id>.
- The upvote route MUST return jsonify(...), never render_template.
- app.js MUST check response.ok before reading the response body.
- projects.json MUST be the only source of project data. app.py MUST NOT contain a
hardcoded list of projects.
- The path to projects.json MUST be built from the location of app.py, not from a bare
relative path.
- Every route that changes a project MUST write the whole list back to projects.json
before it returns a response.
- projects.json MUST be written with json.dump(..., indent=2) so it stays readable in a
diff.
- The create-project route MUST accept POST only, at the path /api/projects.
- The route MUST append the new project to projects.json before it returns.
- The new project's id MUST be one higher than the largest id already in the file.
- A create request whose title is missing, or is empty once surrounding spaces are
removed, MUST be rejected by the server with status code 400, and the rejection MUST
happen before projects.json is opened.
- All project data MUST live in a SQLite database managed by Flask-SQLAlchemy. app.py
MUST NOT read or write projects_seed.json at runtime, except when seeding an empty
database.
- The Project model MUST declare id as the primary key, title as db.String(120) with
nullable=False and unique=True, and likes as db.Integer with default=0.
- The database MUST be created by db.create_all() inside an app.app_context() block when
the server starts.
- init_seed_data() MUST insert the projects from projects_seed.json only when the
projects table is empty, so restarting the server never duplicates rows.
- Any commit the database refuses MUST be followed by db.session.rollback(), and the
route MUST return 400 with a JSON error rather than crashing.
- There MUST be an Author model with id as the primary key and name as db.String(80) with
nullable=False.
- Project MUST have an author_id column that is a db.ForeignKey referencing the authors
table, and MUST NOT allow a project without an author.
- Author MUST declare a db.relationship to Project with backref="author", so that a
project can reach its author as project.author.
- init_seed_data() MUST create one author and attach every seeded project to it.
- The API key MUST be read from the environment with os.getenv("OPENAI_API_KEY"). It MUST
NOT appear in any file that Git tracks.
- All contact with the AI provider MUST live in a new file, ai_service.py, beside app.py.
app.py MUST NOT import the openai package.
- The OpenAI client MUST be created once, when ai_service.py is first imported, and
reused — not created inside a route or on every request.
- The extraction MUST use a Pydantic model as the response format, so that the provider
enforces the shape of the answer. The code MUST NOT inspect the model's reply with
split(), a regular expression, or json.loads().
- The request MUST use temperature 0.1 or lower.
- GITHUB_TOKEN MUST be read from the environment with os.getenv. Like the API key, it
MUST NOT appear in any file that Git tracks.
- All GitHub network access MUST live in a new file, github_service.py, beside app.py.
That file MUST NOT import openai.
- All contact with the AI provider MUST stay in ai_service.py. That file MUST NOT import
requests, and MUST NOT know where the text it is given came from.
- app.py MUST NOT import openai and MUST NOT import requests.
- The README text MUST be cut to at most 4000 characters before it is sent to the
provider.
- A draft MUST NOT be written to the database until the user approves it. The approve
route MUST be the only route that writes to the database, and it MUST NOT call the
provider.
- The in-progress draft and the full message history MUST be held in a module-level
dictionary in ai_service.py, keyed by a session id generated with uuid.uuid4().


## 3. UI Content & Interface Contract
- Hero header: my full name "Devin Thomas", the subtitle "Software Engineering Student at Stevens Institute of Technology", and this bio: "I am a software engineering student interested in building practical technology and improving my programming skills. I enjoy working on projects that combine software, hardware, and problem-solving."
- Action link: a button labelled "See my projects" that links to `#projects`.
- Projects section with id="projects": lists these items:
  - Automated Plant Monitoring System — An ESP32-based system that monitors plant conditions and automates watering.
  - Personal Developer Portfolio — A portfolio website showcasing my software engineering projects and experience.
  - Note-Taking Tool — A tool designed to make taking and organizing notes easier while staying focused.
- Social link: GitHub (https://github.com/devinthms/SSW215-DThomas.git) MUST open in a new tab (target="_blank").
- The page background MUST be dark navy (#1b2a41) with white text.
- The page MUST use semantic landmarks: one <header>, one <nav>, one <main>, one
<footer>, and each content group inside its own <section> with a heading.
- There MUST be exactly one <h1>, and heading levels MUST NOT skip (h1 then h2 then h3).
- <nav> MUST contain a link to the projects section and a link to my GitHub profile.
- Each project MUST be an <article class="card"> inside a container that uses display:
flex, flex-wrap: wrap and gap.
- The "See my projects" button MUST have four visually distinct states: :hover, :focus-
visible, :active, and :disabled.
- A second button labelled "Contact me (coming soon)" MUST be present with the HTML
disabled attribute, and MUST NOT look clickable.
- All four state rules MUST live in style.css.
- Above the projects there MUST be a text input with id="filter-input", and a <label>
bound to it reading "Filter projects".
- There MUST be an element with id="project-count" that reads "Showing X of Y projects".
- As the user types, cards whose text does not contain what was typed MUST be hidden by
adding the class "hidden", and the count MUST update immediately — no button, no page
reload.
- Emptying the box MUST bring every card back.
- style.css MUST define .hidden { display: none; }.
- Each time the filter runs, app.js MUST print the titles of the projects that are still
visible to the console with console.log.
- Each project in projects_db MUST have the keys: id (an integer), title, description,
and likes (an integer).
- Each rendered card MUST carry the attribute data-project-id holding that project's id.
- Visiting http://127.0.0.1:5000/ MUST serve the page, with one card per entry in
projects_db.
- The rendered cards MUST keep the same classes they had in Lab 5, so that the existing
filter in app.js keeps working with no changes to app.js.
- Each card MUST contain a button with class "upvote-btn" reading "Upvote", and an
element with class "like-count" showing that project's likes.
- Clicking Upvote MUST send a POST to /api/projects/<id>/upvote and update only the
number on that card, with no page reload.
- A project with more than 10 likes MUST show a "Trending" badge on its card.
- app.py MUST read projects.json and pass the resulting list to the template, so the page
shows whatever the file currently contains.
- After a successful upvote, the new like count MUST be present in projects.json on disk.
- Above the project list there MUST be a text input with id="new-title" and a button
reading "Add project".
- The input and the button MUST sit in their own block, outside the element that lays the
project cards out, so the existing card layout is unchanged.
- Clicking Add project MUST POST {"title": ...} to /api/projects, and the new card MUST
appear without a page reload.
- A successful create MUST return the new project as JSON with status code 201.
- The page MUST still be rendered by Jinja from templates/index.html, with the project
list coming from a database query.
- GET /api/projects MUST return every project as a JSON array with status code 200, built
from each project's to_dict() method.
- Adding a project and upvoting a project MUST both work exactly as they did in Lab 7,
writing to the database instead of to a file
- A project created with the Add project form MUST be attached to the same seeded author. 
- The page MUST show the author’s name, Devin Thomas, in text visible without clicking or hovering. <!-- written by DT -->
- The server MUST answer a GET request to /api/author with JSON containing an "author" field whose value is the same name the page shows. <!-- written by DT -->
- Above the existing Add project form there MUST be a <textarea> with id="smart-notes"
and a button labelled "Smart create".
- POST /api/projects/smart MUST accept a JSON body containing a "notes" key.
- The extraction MUST produce three fields: title, a short string; summary, one or two
sentences; and technologies, a list of strings.
- The new project MUST be stored in the same projects table as Lab 8, with the
technologies joined into a single text column.
- Notes shorter than 20 characters MUST be rejected with status code 400 before any
request is sent to the provider.
- A successful smart create MUST return the new project as JSON with status code 201.
- If the model refuses the request, the route MUST return 422. If the provider cannot be
reached, the route MUST return 503.
- The page MUST have an "Import from GitHub" form with an input id="repo-owner", an input
id="repo-name", and a button labelled "Fetch draft".
- POST /api/projects/git-start MUST accept a JSON body with "owner" and "repo" keys, and
MUST return {"session_id": ..., "draft": ...} with status code 201.
- The draft MUST have four fields: title, a short string; summary, one or two sentences;
technologies, a list of strings; and difficulty, which MUST be exactly one of "Beginner",
"Intermediate" or "Advanced".
- The draft MUST be shown on the page with a feedback box, a "Send feedback" button and
an "Approve and save" button.
- POST /api/projects/git-refine MUST accept "session_id" and "feedback", MUST return the
updated draft with status code 200, and MUST NOT write to the database.
- POST /api/projects/git-commit MUST accept "session_id", MUST save the approved draft to
the projects table, and MUST return the saved project as JSON with status code 201.
- A session_id that is not in the dictionary MUST be answered with status code 404.
- A repository GitHub does not return MUST be answered with 404, and a README shorter
than 20 characters with 400. Neither case MUST reach the provider.
- A project MUST appear in the list on the page, and in /api/projects, only after it has
been approved.
 POST /api/projects/git-refine-blind MUST accept "session_id" and "feedback" and MUST
return a draft with status code 200.
- The request it sends to the provider MUST contain the feedback text and nothing else:
no README, no earlier draft, and no earlier turn of the conversation.
- It MUST NOT change the stored session, and MUST NOT write to the database. Its answer
is for display only.
- The draft panel MUST have a second button labelled "Refine without history" beside
"Send feedback".

## 4. Acceptance Checklist
- [x] Starting the server creates instance/portfolio.db, and the page shows the projects
that were in projects_seed.json.
- [x] Restarting the server does not duplicate any project.
- [x] Opening http://127.0.0.1:5000/api/projects in the browser shows the projects as
JSON.
- [x] Upvoting changes the count, and the new count is still there after a restart.
- [x] Adding a project whose title already exists does not create a second copy, and the
server does not crash.
- [x] instance/ and *.db are ignored by Git and do not appear in git status.
- [x] instance/portfolio.db contains two tables.
- [x] Deleting instance/portfolio.db and restarting rebuilds both tables with the seed
data.
- [ ] After reloading the page, Devin Thomas is visible on it. <!-- written by DT -->
- [ ] Opening http://127.0.0.1:5000/api/author in the browser, or checking it in the Network tab, shows JSON with an "author" field that matches the name on the page. <!-- written by DT -->
- [ ] .env is ignored by Git and never appears in git status.
- [ ] Pasting a paragraph of notes and pressing Smart create adds a project with a title,
a summary and a technologies list.
- [ ] /api/projects shows the new project with all three fields filled in.
- [ ] Notes shorter than 20 characters come back as 400, and nothing is sent to the
provider.
- [ ] Deleting instance/portfolio.db and restarting rebuilds the table with the new
columns.
- [ ] .env holds two secrets and still never appears in git status.
- [ ] Typing an owner and a repo and pressing Fetch draft shows a draft with all four
fields.
- [ ] Sending feedback changes the draft on the page and leaves /api/projects unchanged.
- [ ] Approve and save adds the project to /api/projects.
- [ ] A repository name that does not exist comes back as 404 and nothing is sent to the
provider.
- [ ] Deleting instance/portfolio.db and restarting rebuilds the table with the
difficulty column.

## 5. Verification
- V1 — The function that fetches a README (`fetch_readme`) MUST return at most 4000
  characters, however long the README it receives is, and MUST be provable without a
  network request. This rule MUST have a test that fails when the behaviour it names
  is removed.

## 6. Audit Protocol
- The "See my projects" button MUST have four visually distinct states: :hover, :focus-
visible, :active, and :disabled.
- A second button labelled "Contact me (coming soon)" MUST be present with the HTML
disabled attribute, and MUST NOT look clickable.
- All four state rules MUST live in style.css.
- Inspect the generated code line by line with `git diff --staged` before committing.