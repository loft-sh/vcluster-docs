import datetime
import importlib.util
import pathlib
import sys
import urllib.error

import pytest

SRC = pathlib.Path(__file__).resolve().parents[1] / ".github/actions/resolve-docs-pr-event/src"
sys.path.insert(0, str(SRC))
spec = importlib.util.spec_from_file_location("community_label_sweep", SRC / "community_label_sweep.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

REPO = "loft-sh/vcluster-docs"
NOW = datetime.datetime(2026, 12, 11, 18, 0, tzinfo=datetime.timezone.utc)


def pr(number, hours_ago=1, head=None, association="FIRST_TIME_CONTRIBUTOR", login="newcomer", labels=None, user_type="User"):
    created = (NOW - datetime.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    head_repo = {"full_name": head} if head is not None else {"full_name": login + "/vcluster-docs"}
    return {"number": number, "created_at": created, "author_association": association,
            "user": {"login": login, "type": user_type}, "labels": labels or [],
            "head": {"repo": head_repo}}


def fake_api(pulls, permission="read", events=None):
    calls = []
    def call(url, token, data=None):
        calls.append((url, data))
        if "/pulls?" in url:
            return pulls
        if url.endswith("/permission"):
            return {"permission": permission}
        if "/events?" in url:
            return (events or {}).get(int(url.split("/issues/")[1].split("/")[0]), [])
        return {}
    return call, calls


def labeled_numbers(calls):
    return [int(url.split("/issues/")[1].split("/")[0]) for url, data in calls
            if url.endswith("/labels") and "/issues/" in url and data == {"labels": ["community"]}]


def run(call):
    return module.sweep(REPO, "token", call=call, now=NOW, log=lambda *args: None)


def test_labels_recent_fork_pr_waiting_for_approval():
    call, calls = fake_api([pr(3232)])
    assert run(call) == [3232]
    assert labeled_numbers(calls) == [3232]
    assert calls[0][0] == "https://api.github.com/repos/loft-sh/vcluster-docs/pulls?state=open&sort=created&direction=desc&per_page=50"


def test_stops_at_prs_older_than_the_window():
    # Older PRs are never backfilled.
    call, calls = fake_api([pr(3240, hours_ago=2), pr(3200, hours_ago=25), pr(3199, hours_ago=1)])
    assert run(call) == [3240]
    assert not any("/3200/" in url or "/3199/" in url for url, _ in calls)


def test_skips_same_repository_prs():
    call, calls = fake_api([pr(3241, head=REPO, association="CONTRIBUTOR")])
    assert run(call) == []
    assert len(calls) == 1


def test_deleted_fork_is_treated_as_a_fork():
    pull = pr(3242)
    pull["head"]["repo"] = None
    call, calls = fake_api([pull])
    assert run(call) == [3242]


@pytest.mark.parametrize("pull", [
    pr(1, association="MEMBER"),
    pr(2, association="OWNER"),
    pr(3, association="COLLABORATOR"),
    pr(4, login="dependabot[bot]"),
    pr(5, user_type="Bot"),
    pr(6, labels=[{"name": "community"}]),
])
def test_ineligible_prs_are_not_labeled(pull):
    call, calls = fake_api([pull])
    assert run(call) == []
    assert labeled_numbers(calls) == []


def test_private_org_member_with_write_access_is_not_labeled():
    call, calls = fake_api([pr(7, association="CONTRIBUTOR", login="employee")], permission="write")
    assert run(call) == []
    assert labeled_numbers(calls) == []


def test_removed_label_stays_removed():
    events = {8: [{"event": "labeled", "label": {"name": "community"}},
                  {"event": "unlabeled", "label": {"name": "community"}}]}
    call, calls = fake_api([pr(8)], events=events)
    assert run(call) == []
    assert labeled_numbers(calls) == []


def test_other_label_history_does_not_block():
    events = {9: [{"event": "labeled", "label": {"name": "follow-up"}}, {"event": "commented"}]}
    call, calls = fake_api([pr(9)], events=events)
    assert run(call) == [9]


def test_api_errors_fail_the_run():
    def call(url, token, data=None):
        if url.endswith("/permission"):
            raise urllib.error.HTTPError(url, 403, "forbidden", {}, None)
        return [pr(10)] if "/pulls?" in url else {}
    with pytest.raises(urllib.error.HTTPError):
        run(call)


def test_full_page_inside_the_window_warns():
    pulls = [pr(100 + n, head=REPO) for n in range(module.PAGE_SIZE)]
    call, _ = fake_api(pulls)
    messages = []
    module.sweep(REPO, "token", call=call, now=NOW, log=messages.append)
    assert any(message.startswith("::warning::") for message in messages)
