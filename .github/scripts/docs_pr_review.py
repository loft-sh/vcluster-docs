#!/usr/bin/env python3
"""Run the Docs Team's docs-pr-review managed agent on a vcluster-docs PR (ENGAI-462).

`gate` decides from the event alone whether a review runs, so skipped PRs never start a
session. `run` signs in to the Docs Team workspace through workload identity federation
(no stored Anthropic key), runs the agent to idle, and posts its reply as one PR comment per
head with this job's GITHUB_TOKEN. The agent itself has read-only GitHub access only.

Standard library only. Logs carry ids, counts and costs, never model text, because the
session reads untrusted PR content and a log line starting `::` is a workflow command.
"""
import json
import os
import secrets
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

DOCS_TEAM = {"djwfyi", "feorlen"}
FORCE_LABEL = "ai-review"
RERUN_COMMAND = "/docs-review"
TRUSTED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
MARKER = "<!-- docs-pr-review head="
AGENT, ENVIRONMENT, VAULT = "docs-team-docs-pr-review", "docs-team", "docs-team"
ANTHROPIC = "https://api.anthropic.com"
GITHUB = "https://api.github.com"
MAX_COMMENT = 65_000
POLL_S, TIMEOUT_S = 15, 25 * 60
WIF_VARS = ("ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_ORGANIZATION_ID",
            "ANTHROPIC_SERVICE_ACCOUNT_ID", "ANTHROPIC_WORKSPACE_ID")


class ReviewError(RuntimeError):
    """Constant, safe text: never a response body or a credential."""


def http(method, url, headers, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    try:
        with urlopen(Request(url, data=data, headers=headers, method=method), timeout=60) as r:
            body = r.read()
            return json.loads(body) if body else {}
    except HTTPError as error:
        raise ReviewError(f"{method} {urlsplit(url).path} failed with status {error.code}") from None
    except (URLError, ValueError, OSError):
        raise ReviewError(f"{method} {urlsplit(url).path} failed") from None


# ---------------------------------------------------------------- gate

def is_docs_file(name):
    return name.endswith((".md", ".mdx"))


def decide(event_name, event, files_of):
    """(run, reason). `files_of(number)` lists the PR's changed paths, called only when needed."""
    if event_name == "issue_comment":
        issue, comment = event.get("issue") or {}, event.get("comment") or {}
        if "pull_request" not in issue:
            return False, "comment is not on a pull request"
        if (comment.get("body") or "").strip().split(maxsplit=1)[:1] != [RERUN_COMMAND]:
            return False, "comment is not the rerun command"
        if comment.get("author_association") not in TRUSTED_ASSOCIATIONS:
            return False, "rerun requested by someone outside the org"
        number, forced = issue["number"], True
    elif event_name == "pull_request_target":
        pr = event["pull_request"]
        if (pr.get("base") or {}).get("ref") != "main":
            return False, "base branch is not main"
        labels = {label["name"] for label in pr.get("labels") or []}
        if event.get("action") == "labeled":
            if (event.get("label") or {}).get("name") != FORCE_LABEL:
                return False, "label is not the force label"
            forced = True
        else:
            forced = FORCE_LABEL in labels
        if not forced:
            user = pr.get("user") or {}
            if pr.get("draft"):
                return False, "draft"
            if user.get("type") == "Bot" or user.get("login", "").endswith("[bot]"):
                return False, "bot author"
            if user.get("login") in DOCS_TEAM:
                return False, "Docs Team author"
        number = pr["number"]
    else:
        return False, f"unsupported event {event_name}"
    if not any(is_docs_file(path) for path in files_of(number)):
        return False, "no .md or .mdx changes"
    return True, "forced" if forced else "engineer docs PR"


def github_headers(token):
    return {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "docs-pr-review"}


def github_pages(token, path):
    items, page = [], 1
    while True:
        batch = http("GET", f"{GITHUB}{path}{'&' if '?' in path else '?'}per_page=100&page={page}",
                     github_headers(token))
        items.extend(batch)
        if len(batch) < 100:
            return items
        page += 1


def gate(env):
    with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
        event = json.load(handle)
    repo, token = env["GITHUB_REPOSITORY"], env["GITHUB_TOKEN"]

    def files_of(number):
        return [f["filename"] for f in github_pages(token, f"/repos/{repo}/pulls/{number}/files")]

    run, reason = decide(env["GITHUB_EVENT_NAME"], event, files_of)
    print(f"run={str(run).lower()} ({reason})")
    number = (event.get("pull_request") or event.get("issue") or {}).get("number", "")
    with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"run={str(run).lower()}\nnumber={number}\n")


# ---------------------------------------------------------------- run

class Anthropic:
    """Workspace bearer from the job's GitHub OIDC token, renewed before it expires."""

    def __init__(self, env, send=http, clock=time.monotonic):
        if any(name in env for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")):
            raise ReviewError("unset static Anthropic credentials; this job signs in through WIF")
        missing = [name for name in WIF_VARS if not env.get(name)]
        if missing:
            raise ReviewError(f"missing {', '.join(missing)}")
        self.env, self.send, self.clock, self.token, self.deadline = env, send, clock, None, 0

    def _oidc(self):
        url = urlsplit(self.env.get("ACTIONS_ID_TOKEN_REQUEST_URL", ""))
        if not self.env.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN") or url.scheme != "https":
            raise ReviewError("no GitHub OIDC token; grant id-token: write")
        query = [(k, v) for k, v in parse_qsl(url.query) if k != "audience"] + [("audience", ANTHROPIC)]
        got = self.send("GET", urlunsplit(url._replace(query=urlencode(query))),
                        {"Authorization": "Bearer " + self.env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
        if not got.get("value"):
            raise ReviewError("GitHub returned no OIDC token")
        return got["value"]

    def _exchange(self):
        token = self.send("POST", ANTHROPIC + "/v1/oauth/token", {"Content-Type": "application/json"}, {
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": self._oidc(),
            "federation_rule_id": self.env["ANTHROPIC_FEDERATION_RULE_ID"],
            "organization_id": self.env["ANTHROPIC_ORGANIZATION_ID"],
            "service_account_id": self.env["ANTHROPIC_SERVICE_ACCOUNT_ID"],
            "workspace_id": self.env["ANTHROPIC_WORKSPACE_ID"],
        })
        lifetime = token.get("expires_in")
        if not token.get("access_token") or type(lifetime) is not int or lifetime < 60:
            raise ReviewError("unexpected WIF token response")
        self.token, self.deadline = token["access_token"], self.clock() + lifetime - 60

    def request(self, method, path, payload=None):
        if self.token is None or self.clock() >= self.deadline:
            self._exchange()
        return self.send(method, ANTHROPIC + path, {
            "Authorization": "Bearer " + self.token, "Content-Type": "application/json",
            "anthropic-version": "2026-10-21", "anthropic-beta": "managed-agents-2026-04-01",
            "anthropic-workspace-id": self.env["ANTHROPIC_WORKSPACE_ID"],
        }, payload)

    def list_all(self, path):
        items, cursor = [], None
        while True:
            page = self.request("GET", f"{path}?limit=100" + (f"&page={quote(cursor, safe='')}" if cursor else ""))
            items.extend(page.get("data", []))
            cursor = page.get("next_page")
            if not cursor:
                return items


def resolve(api):
    """Ids by name, the way docs-team/deploy.py names them. Exactly one of each or fail."""
    def one(path, key, name):
        found = [item["id"] for item in api.list_all(path)
                 if item.get(key) == name and not item.get("archived_at")]
        if len(found) != 1:
            raise ReviewError(f"expected one {path} named {name}, found {len(found)}")
        return found[0]
    return (one("/v1/agents", "name", AGENT), one("/v1/environments", "name", ENVIRONMENT),
            one("/v1/vaults", "display_name", VAULT))


def final_text(events):
    for event in reversed(events):
        if event.get("type") == "agent.message":
            return "".join(b.get("text", "") for b in event.get("content", [])
                           if b.get("type") == "text").strip()
    return ""


def run_session(api, ids, trigger, cents, clock=time.monotonic, sleep=time.sleep):
    agent, environment, vault = ids
    session = api.request("POST", "/v1/sessions", {
        "agent": agent, "environment_id": environment, "vault_ids": [vault],
        "title": "docs-pr-review",
        "budget": {"type": "limit", "max_list_cost": {"amount": str(cents), "currency": "USD"}},
        "initial_events": [{"type": "user.message", "content": [{"type": "text", "text": trigger}]}],
    })
    sid = session["id"]
    print(f"session {sid}", flush=True)
    deadline = clock() + TIMEOUT_S
    try:
        while clock() < deadline:
            # Completion is the session's status, not one stream event (agent-dev skill).
            state = api.request("GET", f"/v1/sessions/{sid}")
            if state.get("status") in ("idle", "terminated"):
                events = api.list_all(f"/v1/sessions/{sid}/events")
                cost = ((state.get("usage") or {}).get("list_cost") or {}).get("amount")
                print(f"{state['status']} after {len(events)} events, cost {cost} cents", flush=True)
                return final_text(events)
            sleep(POLL_S)
        raise ReviewError(f"session {sid} did not finish in {TIMEOUT_S // 60} minutes")
    finally:
        try:
            if api.request("GET", f"/v1/sessions/{sid}").get("status") not in ("idle", "terminated"):
                api.request("POST", f"/v1/sessions/{sid}/events", {"events": [{"type": "user.interrupt"}]})
                sleep(POLL_S)  # CMA archives only an idle session
            api.request("POST", f"/v1/sessions/{sid}/archive")
        except ReviewError:
            print(f"could not archive session {sid}", flush=True)


def comment_body(reply, head):
    marker = f"{MARKER}{head} -->"
    lines = reply.strip().splitlines()
    if lines and lines[0].startswith(MARKER):
        lines = lines[1:]  # the agent's own marker; ours carries the head we reviewed
    body = marker + "\n" + "\n".join(lines).strip()
    if len(body) > MAX_COMMENT:
        body = body[:MAX_COMMENT - 80] + "\n\n_The review was cut to fit a GitHub comment._"
    return body


def post(token, repo, number, head, body):
    """One comment per head: update this head's comment on a rerun, else add a new one."""
    headers = github_headers(token)
    marker = f"{MARKER}{head} -->"
    for comment in github_pages(token, f"/repos/{repo}/issues/{number}/comments"):
        if (comment.get("user") or {}).get("login") == "github-actions[bot]" and \
                (comment.get("body") or "").startswith(marker):
            http("PATCH", f"{GITHUB}/repos/{repo}/issues/comments/{comment['id']}", headers, {"body": body})
            return "updated"
    http("POST", f"{GITHUB}/repos/{repo}/issues/{number}/comments", headers, {"body": body})
    return "created"


def run(env):
    print(f"::stop-commands::{secrets.token_hex(16)}", flush=True)
    repo, token, number = env["GITHUB_REPOSITORY"], env["GITHUB_TOKEN"], env["PR_NUMBER"]
    pr = http("GET", f"{GITHUB}/repos/{repo}/pulls/{number}", github_headers(token))
    if pr["base"]["ref"] != "main":
        raise ReviewError("only PRs into main are reviewed")
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    trigger = (f"Repository: {repo}\nPR number: {number}\nBase SHA: {base}\nHead SHA: {head}\n"
               "Run the docs fact check, then the docs review, and reply with the comment body.")
    api = Anthropic(env)
    reply = run_session(api, resolve(api), trigger, int(env.get("BUDGET_CENTS") or 800))
    if not reply:
        raise ReviewError("the session ended without a reply; nothing posted")
    print(f"comment {post(token, repo, number, head, comment_body(reply, head))} for head {head[:12]}")


if __name__ == "__main__":
    command = {"gate": gate, "run": run}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if command is None:
        sys.exit("usage: docs_pr_review.py gate|run")
    try:
        command(dict(os.environ))
    except ReviewError as error:
        sys.exit(f"docs-pr-review failed: {error}")
