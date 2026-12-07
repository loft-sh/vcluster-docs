#!/usr/bin/env python3
"""Label validated outside contributor pull requests."""
import json
import os
import urllib.error
import urllib.request


OUTSIDE = {"FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "CONTRIBUTOR", "NONE"}


def request(url, token, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def process(event, token, api_url="https://api.github.com", call=request):
    pr = event["pull_request"]
    user = pr.get("user") or {}
    if (pr.get("author_association") not in OUTSIDE or user.get("type") == "Bot"
            or (user.get("login") or "").lower().endswith("[bot]")):
        return
    if any(label.get("name") == "community" for label in pr.get("labels", [])):
        return
    repo_url = api_url.rstrip("/") + "/repos/" + event["repository"]["full_name"]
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
