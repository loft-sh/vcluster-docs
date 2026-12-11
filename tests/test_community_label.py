import importlib.util
import pathlib
import urllib.error

import pytest

spec = importlib.util.spec_from_file_location("community_label", pathlib.Path(__file__).resolve().parents[1] / ".github/actions/resolve-docs-pr-event/src/community_label.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def event(association="CONTRIBUTOR", user=None, labels=None, action="opened"):
    return {"action": action, "repository": {"full_name": "loft-sh/vcluster-docs"}, "pull_request": {
        "number": 3211, "author_association": association,
        "user": user or {"login": "person", "type": "User"}, "labels": labels or []}}


@pytest.mark.parametrize("association", sorted(module.OUTSIDE))
def test_outside_contributors_get_label(association):
    calls = []
    module.process(event(association), "token", call=lambda *args: calls.append(args))
    assert calls[-1][0].endswith("/issues/3211/labels")
    assert calls[-1][2] == {"labels": ["community"]}


@pytest.mark.parametrize("pr", [event("MEMBER"), event("OWNER"), event(user={"login": "robot", "type": "Bot"}), event(user={"login": "dependabot[bot]", "type": "User"}), event(labels=[{"name": "community"}])])
def test_skip(pr):
    module.process(pr, "token", call=lambda *args: pytest.fail("unexpected API call"))


@pytest.mark.parametrize("action", ["edited", "labeled", "closed", "reopened", "synchronize"])
def test_only_opened_prs_get_label(action):
    # A later push or edit must not add the label back after a maintainer removed it.
    module.process(event(action=action), "token", call=lambda *args: pytest.fail("unexpected API call"))


def fake_api(permission="read", permission_status=200, label_status=200):
    """Answer the permission and label lookups; record every call."""
    calls = []
    label_checked = []
    def call(url, token, data=None):
        calls.append((url, token, data))
        if url.endswith("/permission"):
            if permission_status != 200:
                raise urllib.error.HTTPError(url, permission_status, "error", {}, None)
            return {"permission": permission}
        if url.endswith("/labels/community") and label_status != 200 and not label_checked:
            label_checked.append(url)
            raise urllib.error.HTTPError(url, label_status, "error", {}, None)
        return {}
    return call, calls


@pytest.mark.parametrize("permission", ["admin", "write"])
def test_private_org_member_with_write_access_skipped(permission):
    # GITHUB_TOKEN reports private org members as CONTRIBUTOR.
    call, calls = fake_api(permission)
    module.process(event("CONTRIBUTOR", user={"login": "employee", "type": "User"}), "token", call=call)
    assert [c[0] for c in calls] == ["https://api.github.com/repos/loft-sh/vcluster-docs/collaborators/employee/permission"]


@pytest.mark.parametrize("permission", ["read", "none"])
def test_read_only_author_gets_label(permission):
    call, calls = fake_api(permission)
    module.process(event(), "token", call=call)
    assert calls[0][0].endswith("/collaborators/person/permission")
    assert calls[-1][0].endswith("/issues/3211/labels")
    assert calls[-1][2] == {"labels": ["community"]}


def test_unknown_author_permission_404_gets_label():
    call, calls = fake_api(permission_status=404)
    module.process(event(), "token", call=call)
    assert calls[-1][2] == {"labels": ["community"]}


def test_permission_lookup_errors_fail():
    call, calls = fake_api(permission_status=403)
    with pytest.raises(urllib.error.HTTPError):
        module.process(event(), "token", call=call)
    assert len(calls) == 1


def test_create_missing_label():
    call, calls = fake_api(label_status=404)
    module.process(event(), "token", call=call)
    assert calls[-2][2] == {"name": "community", "color": "bec2c8"}
    assert calls[-1][2] == {"labels": ["community"]}


def test_other_api_errors_fail():
    def call(*args):
        raise urllib.error.HTTPError(args[0], 403, "forbidden", {}, None)
    with pytest.raises(urllib.error.HTTPError):
        module.process(event(), "token", call=call)


def test_returns_true_only_when_labeled():
    call, calls = fake_api()
    assert module.process(event(), "token", call=call) is True
    assert module.process(event("MEMBER"), "token", call=call) is False


@pytest.mark.parametrize("kind", ["labeled", "unlabeled"])
def test_label_history_skips(kind):
    # A maintainer's removal sticks even when the sweep labeled the PR before
    # the relay run was approved.
    calls = []
    def call(url, token, data=None):
        calls.append(url)
        if url.endswith("/permission"):
            return {"permission": "read"}
        if "/events?" in url:
            return [{"event": kind, "label": {"name": "community"}}]
        pytest.fail("unexpected API call " + url)
    assert module.process(event(), "token", call=call) is False
    assert calls[-1] == "https://api.github.com/repos/loft-sh/vcluster-docs/issues/3211/events?per_page=100&page=1"


def test_label_history_reads_further_pages_and_caps():
    pages = []
    def call(url, token, data=None):
        if url.endswith("/permission"):
            return {"permission": "read"}
        if "/events?" in url:
            pages.append(url)
            return [{"event": "commented"}] * module.EVENT_PAGE_SIZE
        pytest.fail("unexpected API call " + url)
    with pytest.raises(RuntimeError):
        module.process(event(), "token", call=call)
    assert len(pages) == module.EVENT_PAGES
