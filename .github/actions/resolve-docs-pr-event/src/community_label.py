#!/usr/bin/env python3
"""Label validated outside contributor pull requests."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request


# author_association is only a first filter: GITHUB_TOKEN cannot see private
# org membership, so private members of the org come back as CONTRIBUTOR.
OUTSIDE = {"FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "CONTRIBUTOR", "NONE"}
# The API reports the maintain role as write and triage as read.
WRITE = {"admin", "write"}
LABEL = "community"
# Issue event pages read before giving up; a new PR has a handful of events.
EVENT_PAGES = 3
EVENT_PAGE_SIZE = 100


def request(url, token, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def has_write_access(repo_url, login, token, call):
    """Return True when the author can push to the repository, such as an employee."""
    url = repo_url + "/collaborators/" + urllib.parse.quote(login, safe="") + "/permission"
    try:
        result = call(url, token)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise
    return (result or {}).get("permission") in WRITE


def label_was_used(repo_url, number, token, call):
    """Return True when the label was ever added to or removed from the PR.

    The scheduled sweep and the approved relay run can both reach a PR. Checking
    the history keeps a maintainer's removal sticky for both paths.
    """
    for page in range(1, EVENT_PAGES + 1):
        events = call(repo_url + "/issues/%d/events?per_page=%d&page=%d" % (number, EVENT_PAGE_SIZE, page), token) or []
        if any(event.get("event") in ("labeled", "unlabeled")
               and (event.get("label") or {}).get("name") == LABEL for event in events):
            return True
        if len(events) < EVENT_PAGE_SIZE:
            return False
    raise RuntimeError("PR #%d has more than %d issue events; label it by hand" % (number, EVENT_PAGES * EVENT_PAGE_SIZE))


def process(event, token, api_url="https://api.github.com", call=request):
    """Add the label to an eligible opened PR. Return True when it was added."""
    # Label only when the PR is opened. A later push or edit never adds it back,
    # so a maintainer's removal sticks. A PR whose opened run failed stays
    # unlabeled; with low volume, maintainers label those by hand.
    if event.get("action") != "opened":
        return False
    pr = event["pull_request"]
    user = pr.get("user") or {}
    if (pr.get("author_association") not in OUTSIDE or user.get("type") == "Bot"
            or (user.get("login") or "").lower().endswith("[bot]")):
        return False
    if any(label.get("name") == LABEL for label in pr.get("labels", [])):
        return False
    repo_url = api_url.rstrip("/") + "/repos/" + event["repository"]["full_name"]
    if has_write_access(repo_url, user["login"], token, call):
        return False
    if label_was_used(repo_url, pr["number"], token, call):
        return False
    label_url = repo_url + "/labels/" + LABEL
    try:
        call(label_url, token)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        try:
            call(repo_url + "/labels", token, {"name": LABEL, "color": "bec2c8"})
        except urllib.error.HTTPError as create_error:
            if create_error.code != 422:
                raise
            # Another run may have created it concurrently. Verify before continuing.
            call(label_url, token)
    call(repo_url + "/issues/%d/labels" % pr["number"], token, {"labels": [LABEL]})
    return True


if __name__ == "__main__":
    process(json.loads(os.environ["RESOLVED_PR_EVENT_JSON"]), os.environ["GITHUB_TOKEN"],
            os.environ.get("GITHUB_API_URL", "https://api.github.com"))
