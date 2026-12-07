import os
import uuid
from typing import Literal

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI
from pydantic import BaseModel, Field

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY or "not-configured")


class ProjectExtraction(BaseModel):
    title: str
    summary: str
    technologies: list[str]


class GitHubProjectDraft(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1)
    technologies: list[str]
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]


class ModelRefusal(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


class GitSessionNotFound(Exception):
    pass


git_sessions = {}


def _parse_github_draft(messages: list[dict[str, str]]) -> GitHubProjectDraft:
    if not OPENAI_API_KEY:
        raise ProviderUnavailable("OPENAI_API_KEY is not configured")

    try:
        response = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            temperature=0.1,
            response_format=GitHubProjectDraft,
            messages=messages,
        )
    except APIConnectionError as error:
        raise ProviderUnavailable("Unable to reach the AI provider") from error
    except APIStatusError as error:
        if error.status_code >= 500:
            raise ProviderUnavailable("The AI provider is unavailable") from error
        raise

    if not response.choices:
        raise RuntimeError("The AI provider returned no project draft")

    message = response.choices[0].message
    if message.refusal:
        raise ModelRefusal(message.refusal)
    if message.parsed is None:
        raise RuntimeError("The AI provider returned no parsed project draft")

    return message.parsed


def start_git_session(readme: str) -> tuple[str, GitHubProjectDraft]:
    messages = [
        {
            "role": "system",
            "content": (
                "Create a project draft from the supplied GitHub README. Return a "
                "concise title, a one- or two-sentence summary, technologies "
                "explicitly supported by the README, and difficulty exactly "
                "Beginner, Intermediate, or Advanced. Do not invent details."
            ),
        },
        {"role": "user", "content": readme},
    ]
    draft = _parse_github_draft(messages)
    messages.append({"role": "assistant", "content": draft.model_dump_json()})
    session_id = str(uuid.uuid4())
    git_sessions[session_id] = {"draft": draft, "messages": messages}
    return session_id, draft


def refine_git_session(
    session_id: str, feedback: str
) -> GitHubProjectDraft:
    session = git_sessions.get(session_id)
    if session is None:
        raise GitSessionNotFound(session_id)

    messages = session["messages"] + [
        {
            "role": "user",
            "content": (
                "Revise the current project draft using this feedback. Keep all "
                "four required fields and follow the original README evidence. "
                f"Feedback: {feedback}"
            ),
        }
    ]
    draft = _parse_github_draft(messages)
    messages.append({"role": "assistant", "content": draft.model_dump_json()})
    session["draft"] = draft
    session["messages"] = messages
    return draft


def refine_git_session_blind(
    session_id: str, feedback: str
) -> GitHubProjectDraft:
    if session_id not in git_sessions:
        raise GitSessionNotFound(session_id)

    return _parse_github_draft([{"role": "user", "content": feedback}])


def get_git_draft(session_id: str) -> GitHubProjectDraft:
    session = git_sessions.get(session_id)
    if session is None:
        raise GitSessionNotFound(session_id)
    return session["draft"]


def clear_git_session(session_id: str) -> None:
    if session_id not in git_sessions:
        raise GitSessionNotFound(session_id)
    del git_sessions[session_id]


def extract_project(notes: str) -> ProjectExtraction:
    if not OPENAI_API_KEY:
        raise ProviderUnavailable("OPENAI_API_KEY is not configured")

    try:
        response = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            temperature=0.1,
            response_format=ProjectExtraction,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract a project from the user's notes. Return a concise "
                        "title, a one- or two-sentence summary, and a list of "
                        "technologies explicitly mentioned. Do not invent details."
                    ),
                },
                {"role": "user", "content": notes},
            ],
        )
    except APIConnectionError as error:
        raise ProviderUnavailable("Unable to reach the AI provider") from error
    except APIStatusError as error:
        if error.status_code >= 500:
            raise ProviderUnavailable("The AI provider is unavailable") from error
        raise

    if not response.choices:
        raise RuntimeError("The AI provider returned no project extraction")

    message = response.choices[0].message
    if message.refusal:
        raise ModelRefusal(message.refusal)
    if message.parsed is None:
        raise RuntimeError("The AI provider returned no parsed project extraction")

    return message.parsed
