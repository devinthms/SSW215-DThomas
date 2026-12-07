import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError

from ai_service import (
    GitSessionNotFound,
    ModelRefusal,
    ProviderUnavailable,
    clear_git_session,
    extract_project,
    get_git_draft,
    refine_git_session,
    refine_git_session_blind,
    start_git_session,
)
from github_service import GitHubUnavailable, RepositoryNotFound, fetch_readme

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///portfolio.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False, default="")
    summary = db.Column(db.Text, nullable=False, default="")
    technologies = db.Column(db.Text, nullable=False, default="")
    difficulty = db.Column(db.String(20), nullable=False, default="")
    likes = db.Column(db.Integer, nullable=False, default=0)
    author_id = db.Column(db.Integer, db.ForeignKey("author.id"), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "summary": self.summary,
            "technologies": self.technologies,
            "difficulty": self.difficulty,
            "likes": self.likes,
            "author": self.author.name,
        }


class Author(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    projects = db.relationship("Project", backref="author")


def init_seed_data():
    if db.session.query(Project.id).first() is not None:
        return

    seed_file = Path(__file__).resolve().with_name("projects_seed.json")
    with seed_file.open(encoding="utf-8") as projects_file:
        seed_projects = json.load(projects_file)

    author = Author(name="Devin Thomas")
    db.session.add(author)
    for project_data in seed_projects:
        db.session.add(
            Project(
                id=project_data["id"],
                title=project_data["title"],
                description=project_data["description"],
                summary=project_data["description"],
                likes=project_data["likes"],
                author=author,
            )
        )

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise


def migrate_project_columns():
    columns = {column["name"] for column in inspect(db.engine).get_columns("project")}
    with db.engine.begin() as connection:
        if "summary" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE project ADD COLUMN summary TEXT NOT NULL DEFAULT ''"
            )
            connection.exec_driver_sql(
                "UPDATE project SET summary = description WHERE summary = ''"
            )
        if "technologies" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE project ADD COLUMN technologies TEXT NOT NULL DEFAULT ''"
            )
        if "difficulty" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE project ADD COLUMN difficulty VARCHAR(20) NOT NULL DEFAULT ''"
            )


Path(app.instance_path).mkdir(parents=True, exist_ok=True)
with app.app_context():
    db.create_all()
    migrate_project_columns()
    init_seed_data()


@app.route("/")
def index():
    projects = Project.query.order_by(Project.id).all()
    author = Author.query.order_by(Author.id).first()
    return render_template("index.html", projects=projects, author=author)


@app.route("/api/projects")
def get_projects():
    projects = Project.query.order_by(Project.id).all()
    return jsonify([project.to_dict() for project in projects])


@app.route("/api/author")
def get_author():
    author = Author.query.order_by(Author.id).first()
    if author is None:
        return jsonify(error="Author not found"), 404
    return jsonify(author=author.name)


@app.route("/api/projects/<int:project_id>/upvote", methods=["POST"])
def upvote_project(project_id):
    project = db.session.get(Project, project_id)
    if project is None:
        return jsonify(error="Project not found"), 404

    project.likes += 1
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Unable to upvote project"), 400

    return jsonify(likes=project.likes)


@app.route("/api/projects", methods=["POST"])
def create_project():
    request_data = request.get_json(silent=True)
    if not isinstance(request_data, dict):
        return jsonify(error="A project title is required"), 400

    title = request_data.get("title")
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="A project title is required"), 400

    author = Author.query.order_by(Author.id).first()
    if author is None:
        return jsonify(error="No project author is available"), 400

    project = Project(
        title=title.strip(),
        description="",
        likes=0,
        author=author,
    )
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Unable to create project; the title may already exist"), 400

    return jsonify(project.to_dict()), 201


@app.route("/api/projects/smart", methods=["POST"])
def smart_create_project():
    request_data = request.get_json(silent=True)
    notes = request_data.get("notes") if isinstance(request_data, dict) else None
    if not isinstance(notes, str) or len(notes.strip()) < 20:
        return jsonify(error="Project notes must be at least 20 characters long"), 400

    author = Author.query.order_by(Author.id).first()
    if author is None:
        return jsonify(error="No project author is available"), 400

    try:
        extraction = extract_project(notes.strip())
    except ModelRefusal:
        return jsonify(error="The AI provider refused to create a project"), 422
    except ProviderUnavailable:
        return jsonify(error="The AI provider is unavailable"), 503

    title = extraction.title.strip()
    summary = extraction.summary.strip()
    if not title or len(title) > 120 or not summary:
        return jsonify(error="The AI provider returned invalid project details"), 422

    project = Project(
        title=title,
        description=summary,
        summary=summary,
        technologies=", ".join(
            technology.strip()
            for technology in extraction.technologies
            if technology.strip()
        ),
        likes=0,
        author=author,
    )
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Unable to create project; the title may already exist"), 400

    return jsonify(project.to_dict()), 201


@app.route("/api/projects/git-start", methods=["POST"])
def start_github_import():
    request_data = request.get_json(silent=True)
    owner = request_data.get("owner") if isinstance(request_data, dict) else None
    repo = request_data.get("repo") if isinstance(request_data, dict) else None
    if (
        not isinstance(owner, str)
        or not owner.strip()
        or not isinstance(repo, str)
        or not repo.strip()
    ):
        return jsonify(error="A repository owner and name are required"), 400

    try:
        readme = fetch_readme(owner, repo)
    except RepositoryNotFound:
        return jsonify(error="Repository README not found"), 404
    except GitHubUnavailable:
        return jsonify(error="GitHub is unavailable"), 503

    if len(readme.strip()) < 20:
        return jsonify(error="The repository README must be at least 20 characters"), 400

    try:
        session_id, draft = start_git_session(readme)
    except ModelRefusal:
        return jsonify(error="The AI provider refused to create a project draft"), 422
    except ProviderUnavailable:
        return jsonify(error="The AI provider is unavailable"), 503

    return jsonify(session_id=session_id, draft=draft.model_dump()), 201


@app.route("/api/projects/git-refine", methods=["POST"])
def refine_github_import():
    request_data = request.get_json(silent=True)
    session_id = (
        request_data.get("session_id") if isinstance(request_data, dict) else None
    )
    feedback = request_data.get("feedback") if isinstance(request_data, dict) else None
    if not isinstance(session_id, str) or not isinstance(feedback, str):
        return jsonify(error="A session id and feedback are required"), 400

    try:
        draft = refine_git_session(session_id, feedback)
    except GitSessionNotFound:
        return jsonify(error="Draft session not found"), 404
    except ModelRefusal:
        return jsonify(error="The AI provider refused to revise the draft"), 422
    except ProviderUnavailable:
        return jsonify(error="The AI provider is unavailable"), 503

    return jsonify(draft.model_dump()), 200


@app.route("/api/projects/git-refine-blind", methods=["POST"])
def refine_github_import_blind():
    request_data = request.get_json(silent=True)
    session_id = (
        request_data.get("session_id") if isinstance(request_data, dict) else None
    )
    feedback = request_data.get("feedback") if isinstance(request_data, dict) else None
    if not isinstance(session_id, str) or not isinstance(feedback, str):
        return jsonify(error="A session id and feedback are required"), 400

    try:
        draft = refine_git_session_blind(session_id, feedback)
    except GitSessionNotFound:
        return jsonify(error="Draft session not found"), 404
    except ModelRefusal:
        return jsonify(error="The AI provider refused to revise the draft"), 422
    except ProviderUnavailable:
        return jsonify(error="The AI provider is unavailable"), 503

    return jsonify(draft.model_dump()), 200


@app.route("/api/projects/git-commit", methods=["POST"])
def commit_github_import():
    request_data = request.get_json(silent=True)
    session_id = (
        request_data.get("session_id") if isinstance(request_data, dict) else None
    )
    if not isinstance(session_id, str):
        return jsonify(error="A session id is required"), 400

    try:
        draft = get_git_draft(session_id)
    except GitSessionNotFound:
        return jsonify(error="Draft session not found"), 404

    author = Author.query.order_by(Author.id).first()
    if author is None:
        return jsonify(error="No project author is available"), 400

    summary = draft.summary.strip()
    project = Project(
        title=draft.title.strip(),
        description=summary,
        summary=summary,
        technologies=", ".join(
            technology.strip()
            for technology in draft.technologies
            if technology.strip()
        ),
        difficulty=draft.difficulty,
        likes=0,
        author=author,
    )
    db.session.add(project)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Unable to save project; the title may already exist"), 400

    clear_git_session(session_id)
    return jsonify(project.to_dict()), 201


@app.route("/assets/<path:filename>")
def project_assets(filename):
    return send_from_directory(f"{app.static_folder}/assets", filename)


if __name__ == "__main__":
    app.run(debug=True)
