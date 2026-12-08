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


def label_was_removed(repo_url, number, token, call, per_page=100, max_pages=10):
    """Return True when someone has removed the community label from this PR before.

    A scan that hits max_pages is incomplete, so it also returns True: leaving a
    label off is safer than undoing a maintainer's removal.
    """
    for page in range(1, max_pages + 1):
        events = call(repo_url + "/issues/%d/events?per_page=%d&page=%d" % (number, per_page, page),
                      token) or []
        if any(e.get("event") == "unlabeled" and (e.get("label") or {}).get("name") == "community"
               for e in events):
            return True
        if len(events) < per_page:
            return False
    return True


def process(event, token, api_url="https://api.github.com", call=request):
    pr = event["pull_request"]
    user = pr.get("user") or {}
    if (pr.get("author_association") not in OUTSIDE or user.get("type") == "Bot"
            or (user.get("login") or "").lower().endswith("[bot]")):
        return
    if any(label.get("name") == "community" for label in pr.get("labels", [])):
        return
    repo_url = api_url.rstrip("/") + "/repos/" + event["repository"]["full_name"]
    if has_write_access(repo_url, user["login"], token, call):
        return
    # A maintainer removed the label on purpose; don't add it back on the next push.
    if label_was_removed(repo_url, pr["number"], token, call):
        return
    label_url = repo_url + "/labels/community"
    try:
        call(label_url, token)
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        try:
            call(repo_url + "/labels", token, {"name": "community", "color": "bec2c8"})
        except urllib.error.HTTPError as create_error:
            if create_error.code != 422:
                raise
            # Another run may have created it concurrently. Verify before continuing.
            call(label_url, token)
    call(repo_url + "/issues/%d/labels" % pr["number"], token, {"labels": ["community"]})


if __name__ == "__main__":
    process(json.loads(os.environ["RESOLVED_PR_EVENT_JSON"]), os.environ["GITHUB_TOKEN"],
            os.environ.get("GITHUB_API_URL", "https://api.github.com"))
