import os
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()


class RepositoryNotFound(Exception):
    pass


class GitHubUnavailable(Exception):
    pass


def fetch_readme(owner: str, repo: str) -> str:
    if not owner.strip() or not repo.strip():
        raise ValueError("A repository owner and name are required")

    url = (
        "https://api.github.com/repos/"
        f"{quote(owner.strip(), safe='')}/{quote(repo.strip(), safe='')}/readme"
    )
    headers = {
        "Accept": "application/vnd.github.raw+json",
        "User-Agent": "SSW215-portfolio",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = requests.get(url, headers=headers, timeout=10)
    except requests.RequestException as error:
        raise GitHubUnavailable("Unable to reach GitHub") from error

    if response.status_code == 404:
        raise RepositoryNotFound("Repository README not found")
    try:
        response.raise_for_status()
    except requests.RequestException as error:
        raise GitHubUnavailable("GitHub could not return the README") from error

    return response.text[:400000]
