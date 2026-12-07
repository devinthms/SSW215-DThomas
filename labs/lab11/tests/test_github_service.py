from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import MagicMock, patch

service_spec = spec_from_file_location(
    "lab11_github_service",
    Path(__file__).resolve().parents[1] / "github_service.py",
)
if service_spec is None or service_spec.loader is None:
    raise ImportError("Could not load lab11.github_service")

github_service = module_from_spec(service_spec)
service_spec.loader.exec_module(github_service)


def test_fetch_readme_truncates_to_4000_characters():
    response = MagicMock()
    response.status_code = 200
    response.text = "x" * 5000

    with patch.object(github_service.requests, "get", return_value=response):
        readme = github_service.fetch_readme("owner", "repo")

    assert len(readme) == 4000
