"""Offline tests for docs_pr_review.py: who gets reviewed, and what gets posted."""
import unittest
from unittest.mock import patch

import docs_pr_review as review
from docs_pr_review import ReviewError, comment_body, decide

ENGINEER = {"login": "some-engineer", "type": "User"}


def pr_event(action="opened", user=ENGINEER, draft=False, labels=(), label=None, base="main"):
    event = {"action": action, "pull_request": {
        "number": 7, "draft": draft, "user": user, "base": {"ref": base},
        "labels": [{"name": name} for name in labels]}}
    if label:
        event["label"] = {"name": label}
    return event


def comment_event(body="/docs-review", association="MEMBER", on_pr=True):
    issue = {"number": 7, **({"pull_request": {}} if on_pr else {})}
    return {"issue": issue, "comment": {"body": body, "author_association": association}}


def docs(_):
    return ["vcluster/configure/example.mdx", "static/img/x.png"]


def no_docs(_):
    return ["package.json", "yarn.lock"]


class Gate(unittest.TestCase):
    def check(self, event, expected_run, files=docs, name="pull_request_target"):
        run, reason = decide(name, event, files)
        self.assertEqual(run, expected_run, reason)
        return reason

    def test_engineer_docs_pr_runs(self):
        self.check(pr_event(), True)
        self.check(pr_event(action="ready_for_review"), True)

    def test_skips_before_any_session(self):
        self.check(pr_event(draft=True), False)
        self.check(pr_event(user={"login": "dependabot[bot]", "type": "Bot"}), False)
        self.check(pr_event(user={"login": "renovate[bot]", "type": "Bot"}), False)
        self.check(pr_event(user={"login": "ops-dependency-updater[bot]", "type": "User"}), False)
        self.check(pr_event(user={"login": "feorlen", "type": "User"}), False)
        self.check(pr_event(user={"login": "djwfyi", "type": "User"}), False)
        self.check(pr_event(), False, files=no_docs)
        self.check(pr_event(base="v0.30"), False)

    def test_force_label_overrides_the_skips_but_not_content(self):
        self.check(pr_event(action="labeled", label="ai-review",
                            user={"login": "feorlen", "type": "User"}), True)
        self.check(pr_event(action="labeled", label="ai-review", draft=True), True)
        self.check(pr_event(user={"login": "djwfyi", "type": "User"}, labels=["ai-review"]), True)
        self.check(pr_event(action="labeled", label="ai-review"), False, files=no_docs)

    def test_other_labels_do_not_start_a_review(self):
        self.check(pr_event(action="labeled", label="backport"), False)

    def test_rerun_comment(self):
        self.check(comment_event(), True, name="issue_comment")
        self.check(comment_event(body="/docs-review please"), True, name="issue_comment")
        self.check(comment_event(body="looks good /docs-review"), False, name="issue_comment")
        self.check(comment_event(association="NONE"), False, name="issue_comment")
        self.check(comment_event(on_pr=False), False, name="issue_comment")


class Comment(unittest.TestCase):
    def test_marker_carries_the_reviewed_head(self):
        body = comment_body("<!-- docs-pr-review head=wrong -->\n## Docs fact check\nok", "abc123")
        self.assertTrue(body.startswith("<!-- docs-pr-review head=abc123 -->\n## Docs fact check"))
        self.assertNotIn("head=wrong", body)

    def test_reply_without_marker_gets_one(self):
        self.assertEqual(comment_body("## Docs fact check", "h").splitlines()[0],
                         "<!-- docs-pr-review head=h -->")

    def test_long_reply_fits_a_github_comment(self):
        self.assertLessEqual(len(comment_body("x" * 100_000, "h")), 65_000)



class FakeAPI:
    def __init__(self, lists=None, statuses=("running", "idle")):
        self.lists, self.statuses, self.calls = lists or {}, list(statuses), []

    def list_all(self, path):
        if path.endswith("/events"):
            return [{"type": "agent.message", "content": [{"type": "text", "text": "review"}]}]
        return self.lists.get(path, [])

    def request(self, method, path, payload=None):
        self.calls.append((method, path))
        if method == "POST" and path == "/v1/sessions":
            return {"id": "sesn_1"}
        if method == "GET":
            status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            return {"status": status, "usage": {}}
        return {}


class Session(unittest.TestCase):
    def test_resolve_fails_closed_on_duplicate_names(self):
        one = [{"id": "a", "name": "docs-team-docs-pr-review"}]
        lists = {"/v1/agents": one * 2, "/v1/environments": [{"id": "e", "name": "docs-team"}],
                 "/v1/vaults": [{"id": "v", "display_name": "docs-team"}]}
        with self.assertRaises(ReviewError):
            review.resolve(FakeAPI(lists))
        lists["/v1/agents"] = one
        self.assertEqual(review.resolve(FakeAPI(lists)), ("a", "e", "v"))

    def test_session_runs_to_idle_returns_reply_and_is_archived(self):
        api = FakeAPI()
        self.assertEqual(review.run_session(api, ("a", "e", "v"), "go", 800, sleep=lambda _: None), "review")
        self.assertEqual(api.calls[-1], ("POST", "/v1/sessions/sesn_1/archive"))

    def test_timed_out_session_is_interrupted_before_archive(self):
        api, ticks = FakeAPI(statuses=("running",)), iter(range(0, 10**6, 600))
        with self.assertRaises(ReviewError):
            review.run_session(api, ("a", "e", "v"), "go", 800,
                               clock=lambda: next(ticks), sleep=lambda _: None)
        self.assertIn(("POST", "/v1/sessions/sesn_1/events"), api.calls)
        self.assertEqual(api.calls[-1], ("POST", "/v1/sessions/sesn_1/archive"))


class Post(unittest.TestCase):
    def run_post(self, existing):
        sent = []
        with patch.object(review, "github_pages", return_value=existing), \
                patch.object(review, "http", side_effect=lambda *a: sent.append(a) or {}):
            result = review.post("t", "loft-sh/vcluster-docs", 7, "abc", "body")
        return result, sent

    def test_rerun_on_same_head_updates_its_comment(self):
        mine = {"id": 9, "user": {"login": "github-actions[bot]"},
                "body": "<!-- docs-pr-review head=abc -->\nold"}
        result, sent = self.run_post([mine])
        self.assertEqual(result, "updated")
        self.assertEqual(sent[0][0], "PATCH")

    def test_new_head_or_someone_elses_marker_adds_a_comment(self):
        older = {"id": 8, "user": {"login": "github-actions[bot]"},
                 "body": "<!-- docs-pr-review head=old -->\n"}
        spoof = {"id": 10, "user": {"login": "someone"}, "body": "<!-- docs-pr-review head=abc -->"}
        result, sent = self.run_post([older, spoof])
        self.assertEqual(result, "created")
        self.assertEqual(sent[0][0], "POST")


if __name__ == "__main__":
    unittest.main()
