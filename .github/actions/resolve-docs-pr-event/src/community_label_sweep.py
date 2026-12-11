#!/usr/bin/env python3
"""Label outside contributor fork PRs before their workflow runs are approved.

A first-time contributor's fork PR waits for a maintainer to approve its
`pull_request` relay run. GitHub starts no `workflow_run` consumer for a run
that waits for approval, so the opened-event labeler cannot run before then.
This sweep runs on a schedule from the default branch, reads PR metadata
through the API, and applies the same checks as community_label.process. It
never checks out or runs PR code.
"""
import datetime
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import community_label  # noqa: E402

# Only PRs opened this recently are considered, so the sweep never backfills
# older PRs. The window spans many schedule intervals, so a delayed or failed
# run is retried.
WINDOW = datetime.timedelta(hours=24)
PAGE_SIZE = 50


def parse_time(value):
    return datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def sweep(repository, token, api_url="https://api.github.com", call=community_label.request, now=None, log=print):
    """Label eligible recent fork PRs. Return the labeled PR numbers."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    repo_url = api_url.rstrip("/") + "/repos/" + repository
    pulls = call(repo_url + "/pulls?state=open&sort=created&direction=desc&per_page=%d" % PAGE_SIZE, token) or []
    labeled = []
    for pr in pulls:
        if now - parse_time(pr["created_at"]) > WINDOW:
            break
        # A deleted fork leaves head.repo empty; treat it as a fork.
        head_repo = ((pr.get("head") or {}).get("repo") or {}).get("full_name")
        if head_repo == repository:
            continue
        event = {"action": "opened", "repository": {"full_name": repository}, "pull_request": pr}
        if community_label.process(event, token, api_url, call):
            labeled.append(pr["number"])
            log("Labeled #%d" % pr["number"])
    else:
        if len(pulls) == PAGE_SIZE:
            log("::warning::%d open PRs were opened in the last %s; older ones in that window were not checked"
                % (PAGE_SIZE, WINDOW))
    if not labeled:
        log("No PR needed the %s label" % community_label.LABEL)
    return labeled


if __name__ == "__main__":
    sweep(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"],
          os.environ.get("GITHUB_API_URL", "https://api.github.com"))
