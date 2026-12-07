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


def test_create_missing_label():
    calls = []
    def call(*args):
        calls.append(args)
        if len(calls) == 1:
            raise urllib.error.HTTPError(args[0], 404, "missing", {}, None)
    module.process(event(), "token", call=call)
    assert calls[1][2] == {"name": "community", "color": "bec2c8"}
    assert calls[2][2] == {"labels": ["community"]}


def test_other_api_errors_fail():
    def call(*args):
        raise urllib.error.HTTPError(args[0], 403, "forbidden", {}, None)
    with pytest.raises(urllib.error.HTTPError):
        module.process(event(), "token", call=call)
