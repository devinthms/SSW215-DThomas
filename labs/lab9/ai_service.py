import os

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI
from pydantic import BaseModel

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY or "not-configured")


class ProjectExtraction(BaseModel):
    title: str
    summary: str
    technologies: list[str]


class ModelRefusal(Exception):
    pass


class ProviderUnavailable(Exception):
    pass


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
