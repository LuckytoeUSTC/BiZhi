"""The fixed independent reader route and its private source boundary."""

import json
from pathlib import Path

from .safety import ValidationError
from .state_shards import _safe_path


REPOSITORY = "LuckytoeUSTC/BiZhi"
REPOSITORY_ID = 1482265102
SOURCE_BRANCH = "main"
PAGES_BRANCH = "gh-pages"
PAGES_PREFIX = ""
READER_URL = "https://luckytoeustc.github.io/BiZhi/"
ROUTE_AUTHORIZATION_ID = "owner-clarification-20261214-independent-repository"
ROUTE_AUTHORIZATION_REF = "config/authorization.json#" + ROUTE_AUTHORIZATION_ID
READER_ROUTE = {
    "repository_full_name": REPOSITORY,
    "repository_id": REPOSITORY_ID,
    "branch": PAGES_BRANCH,
    "path_prefix": PAGES_PREFIX,
    "provider": "github_pages",
    "required_visibility": "private",
    "audience": "public",
    "canonical_data_public": False,
}


def reader_route_matches(value, url_field="reader_url"):
    return (isinstance(value, dict) and value.get(url_field) == READER_URL
            and all(type(value.get(key)) is type(expected) and value[key] == expected
                    for key, expected in READER_ROUTE.items()))


def require_reader_configuration(root):
    path = _safe_path(Path(root) / "config/deployment.json")
    try:
        value = json.loads(path.read_bytes())
    except (OSError, ValueError) as error:
        raise ValidationError("The independent BiZhi reader configuration is required") from error
    if not reader_route_matches(value):
        raise ValidationError("Deployment must use the independent BiZhi reader on private gh-pages root")
    return value


def require_reader_url(value):
    if value != READER_URL:
        raise ValidationError("Publication must use the independent BiZhi reader URL; retired routes cannot be reused")
    return value
