import importlib.util
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest

SRC = Path(__file__).resolve().parents[1] / '.github/actions/resolve-docs-pr-event/src'
spec = importlib.util.spec_from_file_location('docs_resolver', SRC / 'resolve.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
A, B = 'a' * 40, 'b' * 40
REPO = {'full_name': 'org/docs', 'default_branch': 'main'}
SOURCE = '.github/workflows/pull-request-events.yaml'


class FakeAPI:
    repo = 'org/docs'

    def __init__(self, fork=False):
        self.run = {'id': 10, 'run_attempt': 1, 'event': 'pull_request', 'status': 'completed',
                    'conclusion': 'success', 'path': SOURCE, 'workflow_id': 11, 'repository': REPO,
                    'head_repository': {'full_name': 'fork/docs' if fork else 'org/docs'},
                    'head_branch': 'feature', 'head_sha': A, 'display_title': 'docs-pr-event:"edited":""'}
        self.pr = {'number': 1, 'head': {'ref': 'feature', 'sha': A, 'repo': self.run['head_repository'].copy()},
                   'base': {'ref': 'main', 'repo': {'full_name': 'org/docs'}},
                   'merged': False, 'merge_commit_sha': None, 'body': 'before\n<!-- secret\ntext -->after',
                   'labels': []}
        # GitHub returns no commit association for some fork PR heads (#3227).
        self.candidates = [] if fork else [{'number': 1, 'base': {'ref': 'main'}}]
        self.listed = None
        self.attempts = {}
        self.comments = []
        self.paths = []

    def list_pulls(self, path):
        # Mirrors GET /pulls?head=owner:branch, which filters on the PR head.
        query = parse_qs(urlsplit(path).query)
        assert query['state'] == ['all']
        if self.listed is not None: return self.listed
        head = self.pr['head']
        owner = head['repo']['full_name'].split('/')[0] if isinstance(head.get('repo'), dict) else None
        if query['head'] != ['%s:%s' % (owner, head['ref'])]: return []
        summary = {key: value for key, value in self.pr.items() if key != 'merged'}
        return [dict(summary, merged_at='2026-12-09T15:00:00Z' if self.pr['merged'] else None)]

    def get(self, path):
        self.paths.append(path)
        if path == '': return REPO
        if path.startswith('/actions/runs/'): return self.attempts.get(int(path.rsplit('/', 1)[-1]), self.run)
        if path.startswith('/actions/workflows/'): return {'id': 11, 'path': SOURCE}
        if path.startswith('/commits/'): return self.candidates
        if path.startswith('/pulls?'): return self.list_pulls(path)
        if path.startswith('/pulls/'): return dict(self.pr, number=int(path.split('/')[-1]))
        if path.startswith('/issues/'): return self.comments
        raise AssertionError(path)


@pytest.fixture(autouse=True)
def context(monkeypatch):
    monkeypatch.setenv('GITHUB_REF', 'refs/heads/main')
    monkeypatch.setenv('GITHUB_WORKFLOW_REF', 'org/docs/.github/workflows/consumer.yaml@refs/heads/main')
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_run')


def payload():
    return {'repository': REPO, 'action': 'completed', 'workflow_run': {'id': 10, 'run_attempt': 1, 'head_sha': A}}


@pytest.mark.parametrize('fork', [False, True])
def test_matches_repo_or_fork(fork):
    event, found, _ = r.resolve(FakeAPI(fork), payload(), SOURCE)
    assert event['action'] == 'edited' and event['number'] == 1 and not found


def test_rejects_wrong_fork_and_base_repo():
    api = FakeAPI(True)
    api.pr['head']['repo']['full_name'] = 'attacker/docs'
    assert r.resolve(api, payload(), SOURCE) is None
    api.pr['head']['repo'] = api.run['head_repository']
    api.pr['base']['repo']['full_name'] = 'other/docs'
    assert r.resolve(api, payload(), SOURCE) is None


def test_fork_resolves_without_commit_association():
    api = FakeAPI(True)
    event, *_ = r.resolve(api, payload(), SOURCE)
    assert event['number'] == 1 and event['pull_request']['head']['repo']['full_name'] == 'fork/docs'
    listing = next(path for path in api.paths if path.startswith('/pulls?'))
    assert parse_qs(urlsplit(listing).query)['head'] == ['fork:feature']


def test_merged_fork_resolves_without_commit_association():
    api = FakeAPI(True); api.pr.update(merged=True, merge_commit_sha=B)
    api.run['display_title'] = 'docs-pr-event:"closed":""'
    event, *_ = r.resolve(api, payload(), SOURCE)
    assert event['action'] == 'closed' and event['number'] == 1


def test_head_listing_encodes_branch():
    api = FakeAPI(True); api.run['head_branch'] = api.pr['head']['ref'] = 'fix/a&state=open#b'
    event, *_ = r.resolve(api, payload(), SOURCE)
    listing = next(path for path in api.paths if path.startswith('/pulls?'))
    assert event['number'] == 1 and 'fix%2Fa%26state%3Dopen%23b' in listing
    assert parse_qs(urlsplit(listing).query)['state'] == ['all']


def test_head_listing_skips_other_commits_and_deleted_forks():
    api = FakeAPI(True)
    api.listed = [{'number': 2, 'base': {'ref': 'main'}, 'head': {'sha': B, 'ref': 'feature', 'repo': {'full_name': 'fork/docs'}}},
                  {'number': 3, 'base': {'ref': 'main'}, 'head': {'sha': A, 'ref': 'feature', 'repo': None}},
                  {'number': 4, 'base': {'ref': 'main'}, 'merged_at': None, 'merge_commit_sha': A,
                   'head': {'sha': B, 'ref': 'feature', 'repo': {'full_name': 'fork/docs'}}}]
    assert r.resolve(api, payload(), SOURCE) is None
    assert not any(path.startswith('/pulls/') for path in api.paths)


def test_head_listing_pagination_fails_closed():
    api = FakeAPI(True)
    api.listed = [{'number': 2, 'base': {'ref': 'main'}, 'head': {'sha': B, 'ref': 'feature', 'repo': {'full_name': 'fork/docs'}}}] * 100
    with pytest.raises(r.Invalid, match='pagination'): r.resolve(api, payload(), SOURCE)
    assert sum(path.startswith('/pulls?') for path in api.paths) == 3


def approved(api, earlier):
    api.run['run_attempt'] = 2
    api.attempts[1] = dict(api.run, run_attempt=1, conclusion=earlier)
    data = payload(); data['workflow_run']['run_attempt'] = 2
    return data


def test_first_attempt_is_first_run():
    api = FakeAPI(True)
    assert r.resolve(api, payload(), SOURCE)[2] is True
    assert not any('/attempts/' in path and not path.endswith('/attempts/1') for path in api.paths)


def test_approved_fork_run_is_first_run():
    # Approving a first-time contributor's run starts attempt 2 (#3227).
    api = FakeAPI(True); data = approved(api, 'action_required')
    assert r.resolve(api, data, SOURCE)[2] is True


def test_rerun_is_not_first_run():
    api = FakeAPI(True); data = approved(api, 'success')
    assert r.resolve(api, data, SOURCE)[2] is False
    api = FakeAPI(True); api.run['run_attempt'] = 4
    data = payload(); data['workflow_run']['run_attempt'] = 4
    assert r.resolve(api, data, SOURCE)[2] is False
    assert sum('/attempts/' in path for path in api.paths) == 1


def test_earlier_attempt_identity_is_checked():
    api = FakeAPI(True); data = approved(api, 'action_required')
    api.attempts[1]['id'] = 99
    with pytest.raises(r.Invalid, match='signal attempt'): r.resolve(api, data, SOURCE)


def test_payload_head_repo_must_match():
    data = payload()
    data['workflow_run']['head_repository'] = {'full_name': 'other/docs'}
    with pytest.raises(r.Invalid): r.resolve(FakeAPI(), data, SOURCE)


@pytest.mark.parametrize('field,value', [('id', 20), ('run_attempt', 2), ('path', '.github/workflows/other.yaml'),
                                        ('workflow_id', 12), ('event', 'push'), ('conclusion', 'failure')])
def test_rejects_forged_run(field, value):
    api = FakeAPI(); api.run[field] = value
    with pytest.raises(r.Invalid): r.resolve(api, payload(), SOURCE)


def test_rejects_nondefault_context(monkeypatch):
    monkeypatch.setenv('GITHUB_REF', 'refs/heads/feature')
    with pytest.raises(r.Invalid): r.resolve(FakeAPI(), payload(), SOURCE)


def test_stale_head_and_candidate_base():
    api = FakeAPI(); api.pr['head']['sha'] = B
    assert r.resolve(api, payload(), SOURCE) is None
    api.pr['head']['sha'] = A; api.candidates[0]['base']['ref'] = 'next'; api.listed = []
    assert r.resolve(api, payload(), SOURCE) is None


def test_expected_base_and_merged_sha():
    api = FakeAPI(); api.pr['base']['ref'] = 'next'; api.candidates[0]['base']['ref'] = 'next'
    assert r.resolve(api, payload(), SOURCE, 'main') is None
    api.pr.update(merged=True, merge_commit_sha=A); api.pr['head']['sha'] = B
    api.run['display_title'] = 'docs-pr-event:"closed":""'
    event, *_ = r.resolve(api, payload(), SOURCE, 'next')
    assert event['action'] == 'closed'


@pytest.mark.parametrize('action,label,labels,expected', [
    ('closed', '', ['backport-v0.38', 'forwardport-main'], 'closed'),
    ('labeled', 'backport-v0.38', ['backport-v0.38', 'backport-v5.0'], 'labeled'),
    ('labeled', 'forwardport-main', ['forwardport-main'], 'labeled'),
])
def test_port_signal_action_and_label_are_preserved(action, label, labels, expected):
    api = FakeAPI()
    api.pr.update(merged=True, merge_commit_sha=A, labels=[{'name': name} for name in labels])
    api.run['display_title'] = 'docs-pr-event:%s:%s' % (json.dumps(action), json.dumps(label))
    event, *_ = r.resolve(api, payload(), SOURCE)
    assert event['action'] == expected
    if action == 'labeled':
        assert event['label'] == {'name': label}


def test_ready_for_review_signal_is_preserved():
    api = FakeAPI()
    api.run['display_title'] = 'docs-pr-event:"ready_for_review":""'
    event, *_ = r.resolve(api, payload(), SOURCE)
    assert event['action'] == 'ready_for_review'
    assert 'label' not in event


def test_unrelated_or_removed_label_signal_is_ineligible():
    api = FakeAPI()
    api.pr.update(merged=True, merge_commit_sha=A, labels=[{'name': 'backport-v0.38'}])
    api.run['display_title'] = 'docs-pr-event:"labeled":"follow-up"'
    assert r.resolve(api, payload(), SOURCE) is None


@pytest.mark.parametrize('title', ['', 'docs-pr-event:"made-up":""', 'docs-pr-event:"closed":"oops"'])
def test_rejects_invalid_signal_hints(title):
    api = FakeAPI(); api.run['display_title'] = title
    with pytest.raises(r.Invalid, match='signal hint|unexpected signal label'):
        r.resolve(api, payload(), SOURCE)


def test_ambiguous_and_candidate_cap():
    api = FakeAPI(); api.candidates.append({'number': 2, 'base': {'ref': 'main'}})
    assert r.resolve(api, payload(), SOURCE) is None
    api.candidates = [{'number': n, 'base': {'ref': 'main'}} for n in range(1, 12)]
    with pytest.raises(r.Invalid): r.resolve(api, payload(), SOURCE)


@pytest.mark.parametrize('author,body,expected', [
    ('github-actions[bot]', '<!-- docs-follow-up -->\nlink', True),
    ('loft-bot', 'https://linear.app/loft/issue/DOC-123/title', True),
    ('other', '<!-- docs-follow-up -->', False),
    ('loft-bot', 'see https://linear.app/loft/issue/DOC-123', False),
])
def test_followup_dedupe(author, body, expected):
    api = FakeAPI(); api.pr['labels'] = [{'name': 'follow-up'}]
    api.comments = [{'user': {'login': author}, 'body': body}]
    event, found, _ = r.resolve(api, payload(), SOURCE)
    assert found == expected and event['pull_request']['labels'] == [{'name': 'follow-up'}]


def test_no_comment_query_without_label():
    api = FakeAPI(); r.resolve(api, payload(), SOURCE)
    assert not any(path.startswith('/issues/') for path in api.paths)


def test_comment_pagination_fails_closed():
    api = FakeAPI(); api.pr['labels'] = [{'name': 'follow-up'}]
    api.comments = [{'user': {'login': 'user'}, 'body': ''}] * 100
    with pytest.raises(r.Invalid): r.resolve(api, payload(), SOURCE)
    assert sum(path.startswith('/issues/') for path in api.paths) == 3


def test_output_body_and_bridge(tmp_path, monkeypatch):
    monkeypatch.setenv('GITHUB_OUTPUT', str(tmp_path / 'out'))
    monkeypatch.setenv('RUNNER_TEMP', str(tmp_path))
    monkeypatch.setenv('GITHUB_REPOSITORY', 'org/docs')
    api = FakeAPI(); api.pr['body'] += '\nghadelimiter_injection\n::error::x'
    r.write_result(r.resolve(api, payload(), SOURCE))
    text = (tmp_path / 'out').read_text()
    assert 'before\nafter\nghadelimiter_injection\n::error::x' in text
    assert '<!-- secret' not in text.split('body-without-comments<<', 1)[1]
    assert text.split('first-run<<', 1)[1].split('\n', 2)[1] == 'true'
    path = next(tmp_path.glob('docs-pr-event-*'))
    node_options = text.split('node-options<<', 1)[1].split('\n', 2)[1]
    env = dict(os.environ, RESOLVED_PR_EVENT_PATH=str(path), NODE_OPTIONS=node_options)
    result = subprocess.run(['node', '-e',
                             "console.log(JSON.stringify([process.env.GITHUB_EVENT_NAME, JSON.parse(require('fs').readFileSync(process.env.GITHUB_EVENT_PATH)).number]))"],
                            env=env, text=True, capture_output=True, check=True)
    assert json.loads(result.stdout) == ['pull_request', 1]


def test_api_request_budget_fails_before_network():
    api = r.API('unused', 'org/docs')
    api.calls = 30
    with pytest.raises(r.Invalid, match='API call limit'):
        api.get('/pulls/1')


def http_error(code, headers=None):
    return HTTPError('https://api.github.com/repos/org/docs/pulls/1', code, 'error', headers or {}, None)


@pytest.mark.parametrize('failure', [http_error(500), http_error(429, {'Retry-After': '100'}), URLError('connection reset'), TimeoutError('timed out')])
def test_api_retries_transient_failure_then_succeeds(monkeypatch, failure):
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = b'{"ok": true}'
    opener = Mock()
    opener.open.side_effect = [failure, response]
    sleep = Mock()
    monkeypatch.setattr(r.urllib.request, 'build_opener', lambda *args: opener)
    monkeypatch.setattr(r.time, 'sleep', sleep)
    assert r.API('secret', 'org/docs').get('/pulls/1') == {'ok': True}
    assert opener.open.call_count == 2
    sleep.assert_called_once_with(30 if isinstance(failure, HTTPError) and failure.code == 429 else 2)


@pytest.mark.parametrize('failure, cause', [(http_error(503), 'HTTP 503'), (URLError('connection reset'), 'connection reset')])
def test_api_retry_exhausted_reports_cause_and_path(monkeypatch, failure, cause):
    opener = Mock()
    opener.open.side_effect = failure
    sleep = Mock()
    monkeypatch.setattr(r.urllib.request, 'build_opener', lambda *args: opener)
    monkeypatch.setattr(r.time, 'sleep', sleep)
    with pytest.raises(r.Invalid) as error:
        r.API('secret', 'org/docs').get('/pulls/1')
    assert cause in str(error.value) and '/pulls/1' in str(error.value)
    assert 'secret' not in str(error.value)
    assert opener.open.call_count == 3
    assert [call.args[0] for call in sleep.call_args_list] == [2, 5]


def test_api_does_not_retry_404(monkeypatch):
    opener = Mock()
    opener.open.side_effect = http_error(404)
    sleep = Mock()
    monkeypatch.setattr(r.urllib.request, 'build_opener', lambda *args: opener)
    monkeypatch.setattr(r.time, 'sleep', sleep)
    with pytest.raises(r.Invalid, match='HTTP 404'):
        r.API('secret', 'org/docs').get('/pulls/1')
    assert opener.open.call_count == 1
    sleep.assert_not_called()


def test_output_delimiter_collision_is_retried(tmp_path, monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setenv('GITHUB_OUTPUT', str(tmp_path / 'out'))
    values = iter(['collision', 'unique'])
    monkeypatch.setattr(r.uuid, 'uuid4', lambda: SimpleNamespace(hex=next(values)))
    r.write_values({'body': 'ghadelimiter_collision\n::error::untrusted'})
    text = (tmp_path / 'out').read_text()
    assert text.startswith('body<<ghadelimiter_unique\n')
    assert text.endswith('\nghadelimiter_unique\n')


def test_bootstrap_rejects_wrong_repository(tmp_path):
    path = tmp_path / 'event.json'
    path.write_text(json.dumps({'pull_request': {'number': 1}, 'repository': {'full_name': 'other/docs'}}))
    env = dict(os.environ, RESOLVED_PR_EVENT_PATH=str(path), GITHUB_REPOSITORY='org/docs')
    result = subprocess.run(['node', '--require', str(SRC / 'event-bootstrap.cjs'), '-e', 'process.exit(0)'],
                            env=env, text=True, capture_output=True)
    assert result.returncode != 0
    assert 'Unable to restore validated' in result.stderr
