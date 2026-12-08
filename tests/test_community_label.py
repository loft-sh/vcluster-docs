import importlib.util
import pathlib
import urllib.error

import pytest

spec = importlib.util.spec_from_file_location("community_label", pathlib.Path(__file__).resolve().parents[1] / ".github/actions/resolve-docs-pr-event/src/community_label.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def event(association="CONTRIBUTOR", user=None, labels=None):
    return {"repository": {"full_name": "loft-sh/vcluster-docs"}, "pull_request": {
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


def unlabeled(name="community"):
    return {"event": "unlabeled", "label": {"name": name}, "actor": {"login": "maintainer"}}


def fake_api(permission="read", permission_status=200, label_status=200, events=None):
    """Answer the permission, event and label lookups; record every call.

    events is a list of pages returned by the issue events endpoint.
    """
    calls = []
    pages = list(events or [[]])
    label_checked = []
    def call(url, token, data=None):
        calls.append((url, token, data))
        if url.endswith("/permission"):
            if permission_status != 200:
                raise urllib.error.HTTPError(url, permission_status, "error", {}, None)
            return {"permission": permission}
        if "/events?" in url:
            page = int(url.rsplit("page=", 1)[1])
            return pages[page - 1] if page <= len(pages) else []
        if url.endswith("/labels/community") and label_status != 200 and not label_checked:
            label_checked.append(url)
            raise urllib.error.HTTPError(url, label_status, "error", {}, None)
        return {}
    return call, calls


def test_maintainer_removed_label_not_readded():
    call, calls = fake_api(events=[[{"event": "labeled", "label": {"name": "community"}}, unlabeled()]])
    module.process(event(), "token", call=call)
    assert not any(c[0].endswith("/issues/3211/labels") for c in calls)


def test_removed_label_found_on_later_page():
    filler = [{"event": "committed"}] * 100
    call, calls = fake_api(events=[filler, [unlabeled()]])
    module.process(event(), "token", call=call)
    assert [c[0] for c in calls if "/events?" in c[0]][-1].endswith("page=2")
    assert not any(c[0].endswith("/issues/3211/labels") for c in calls)


def test_incomplete_event_scan_skips_label():
    # Ten full pages, with the removal on page 11: the scan stops at its cap.
    filler = [{"event": "committed"}] * 100
    call, calls = fake_api(events=[filler] * 10 + [[unlabeled()]])
    module.process(event(), "token", call=call)
    assert len([c for c in calls if "/events?" in c[0]]) == 10
    assert not any(c[0].endswith("/issues/3211/labels") for c in calls)


def test_other_label_removed_still_labels():
    call, calls = fake_api(events=[[unlabeled("documentation")]])
    module.process(event(), "token", call=call)
    assert calls[-1][2] == {"labels": ["community"]}


def test_events_lookup_errors_fail():
    def call(url, token, data=None):
        if "/events?" in url:
            raise urllib.error.HTTPError(url, 500, "error", {}, None)
        return {"permission": "read"}
    with pytest.raises(urllib.error.HTTPError):
        module.process(event(), "token", call=call)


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
