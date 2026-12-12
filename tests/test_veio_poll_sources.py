# -*- coding: utf-8 -*-
"""اختبارات مصادر Poll — الشبكة محقونة، الحالة صادقة، والأسرار لا تظهر أبدًا."""
from __future__ import annotations

import json

import pytest

from modules.integration.veio_connectors import VeioIntegrationHub
from modules.integration.veio_poll_sources import (
    MAX_RESULTS_PER_POLL, GmailPollSource, GoogleDrivePollSource,
    GraphMailPollSource, NotionPollSource, PollSourceError, SlackPollSource,
    SourceRegistry, TargetCatalogProvider, default_sources,
    register_into_host, seed_target_catalog)


def _fetch_ok(body) -> object:
    """fetch مزيف: يرجع 200 مع نص جاهز — بلا شبكة إطلاقًا."""
    text = body if isinstance(body, str) else json.dumps(body)

    def fetch(url, headers, body=None):
        return 200, text
    return fetch


def _resolver(token='tok'):
    return lambda ref: token


# --- الحالة الصادقة -----------------------------------------------------------------

def test_needs_setup_without_fetch_and_resolver():
    source = GmailPollSource()
    status = source.status()
    assert status['status'] == 'needs_setup'
    assert set(status['missing']) == {'fetch', 'token_resolver'}
    assert source.poll() == []


def test_needs_setup_missing_token_ref():
    source = GmailPollSource(fetch=_fetch_ok({'messages': []}),
                             token_resolver=_resolver(), settings={})
    assert source.status()['status'] == 'needs_setup'
    assert 'token_ref' in source.status()['missing']


def test_ready_when_fully_bound():
    source = GmailPollSource(fetch=_fetch_ok({'messages': []}),
                             token_resolver=_resolver(),
                             settings={'token_ref': 'ref-1'})
    assert source.status()['status'] == 'not_polled'
    assert source.poll() == []
    assert source.status()['status'] == 'ready'


# --- Gmail ---------------------------------------------------------------------------

def test_gmail_poll_produces_normalized_events():
    body = {'messages': [{'id': f'm{i}', 'threadId': f't{i}'} for i in range(3)]}
    source = GmailPollSource(fetch=_fetch_ok(body), token_resolver=_resolver(),
                             settings={'token_ref': 'ref'})
    events = source.poll()
    assert [e['external_id'] for e in events] == ['m0', 'm1', 'm2']
    assert all(e['source'] == 'gmail' for e in events)
    assert all(e['kind'] == 'message.received' for e in events)
    assert events[0]['payload']['thread_id'] == 't0'


def test_results_capped():
    body = {'messages': [{'id': f'm{i}'} for i in range(MAX_RESULTS_PER_POLL + 15)]}
    source = GmailPollSource(fetch=_fetch_ok(body), token_resolver=_resolver(),
                             settings={'token_ref': 'ref'})
    assert len(source.poll()) == MAX_RESULTS_PER_POLL


# --- Google Drive ----------------------------------------------------------------------

def test_drive_external_id_stable_per_revision():
    body = {'files': [{'id': 'f1', 'name': 'تقرير.xlsx', 'mimeType': 'x',
                       'modifiedTime': '2026-12-12T10:00:00Z'}]}
    source = GoogleDrivePollSource(fetch=_fetch_ok(body),
                                   token_resolver=_resolver(),
                                   settings={'token_ref': 'ref'})
    first = source.poll()[0]
    second = source.poll()[0]
    assert first['external_id'] == second['external_id'] == 'f1:2026-12-12T10:00:00Z'
    assert first['kind'] == 'file.changed'
    assert first['occurred_at'] == '2026-12-12T10:00:00Z'


def test_drive_changed_file_gets_new_external_id():
    first = _fetch_ok({'files': [{'id': 'f1', 'modifiedTime': 'T1'}]})
    second = _fetch_ok({'files': [{'id': 'f1', 'modifiedTime': 'T2'}]})
    source = GoogleDrivePollSource(fetch=first, token_resolver=_resolver(),
                                   settings={'token_ref': 'ref'})
    assert source.poll()[0]['external_id'].endswith('T1')
    source._fetch = second
    assert source.poll()[0]['external_id'].endswith('T2')


# --- Microsoft Graph --------------------------------------------------------------------

def test_graph_mail_extracts_sender_and_time():
    body = {'value': [{'id': 'AA1', 'subject': 'اجتماع',
                       'from': {'emailAddress': {'address': 'a@b.c'}},
                       'receivedDateTime': '2026-12-12T09:00:00Z'}]}
    source = GraphMailPollSource(fetch=_fetch_ok(body),
                                 token_resolver=_resolver(),
                                 settings={'token_ref': 'ref'})
    event = source.poll()[0]
    assert event['payload']['from'] == 'a@b.c'
    assert event['occurred_at'] == '2026-12-12T09:00:00Z'


def test_graph_mail_tolerates_missing_sender():
    body = {'value': [{'id': 'AA2', 'subject': 'بلا مرسل'}]}
    source = GraphMailPollSource(fetch=_fetch_ok(body),
                                 token_resolver=_resolver(),
                                 settings={'token_ref': 'ref'})
    assert source.poll()[0]['payload']['from'] == ''


# --- Slack --------------------------------------------------------------------------------

def test_slack_requires_channel():
    source = SlackPollSource(fetch=_fetch_ok({'ok': True, 'messages': []}),
                             token_resolver=_resolver(),
                             settings={'token_ref': 'ref'})
    assert source.poll() == []
    assert 'channel' in source.last_error


def test_slack_api_error_is_reported():
    source = SlackPollSource(fetch=_fetch_ok({'ok': False, 'error': 'channel_not_found'}),
                             token_resolver=_resolver(),
                             settings={'token_ref': 'ref', 'channel': 'C1'})
    assert source.poll() == []
    assert 'channel_not_found' in source.last_error


def test_slack_happy_path():
    body = {'ok': True, 'messages': [{'ts': '1712000000.000100', 'text': 'مرحبا'}]}
    source = SlackPollSource(fetch=_fetch_ok(body), token_resolver=_resolver(),
                             settings={'token_ref': 'ref', 'channel': 'C1'})
    event = source.poll()[0]
    assert event['external_id'] == 'C1:1712000000.000100'
    assert event['payload']['text'] == 'مرحبا'


# --- Notion ---------------------------------------------------------------------------------

def test_notion_posts_page_size():
    seen = {}

    def fetch(url, headers, body=None):
        seen['url'] = url
        seen['body'] = body
        seen['headers'] = headers
        return 200, json.dumps({'results': [{'id': 'page-1',
                                             'object': 'page',
                                             'last_edited_time': '2026-12-12T00:00:00Z'}]})
    source = NotionPollSource(fetch=fetch, token_resolver=_resolver(),
                              settings={'token_ref': 'ref'})
    event = source.poll()[0]
    assert seen['url'].endswith('/v1/search')
    assert json.loads(seen['body']) == {'page_size': MAX_RESULTS_PER_POLL}
    assert seen['headers']['Notion-Version']
    assert event['external_id'] == 'page-1'
    assert event['kind'] == 'document.updated'


# --- الأخطاء المرصودة بلا أسرار ------------------------------------------------------------

def test_http_error_recorded_not_raised():
    def fetch(url, headers, body=None):
        return 401, json.dumps({'error': 'unauthorized'})
    source = GmailPollSource(fetch=fetch, token_resolver=_resolver(),
                             settings={'token_ref': 'ref'})
    assert source.poll() == []
    assert source.status()['status'] == 'error'
    assert '401' in source.last_error


def test_invalid_json_is_error():
    source = GmailPollSource(fetch=_fetch_ok('<html>not json</html>'),
                             token_resolver=_resolver(),
                             settings={'token_ref': 'ref'})
    assert source.poll() == []
    assert 'JSON' in source.last_error


def test_resolver_error_is_scrubbed_of_secrets():
    secret = 'xoxb-abcdefghij-123456789'

    def resolver(ref):
        raise RuntimeError(f'boom {secret}')
    source = GmailPollSource(fetch=_fetch_ok({'messages': []}),
                             token_resolver=resolver,
                             settings={'token_ref': 'ref'})
    events = source.poll()
    assert events == []
    assert secret not in source.last_error


# --- السجل والربط بالمضيف ---------------------------------------------------------------------

def _stub_host():
    class StubHost:
        def __init__(self):
            self.registered = {}

        def register_poll_source(self, name, callback):
            self.registered[name] = callback
    return StubHost()


def test_registry_rejects_duplicate_and_reports_honestly():
    registry = default_sources()
    assert len(registry.sources()) == 5
    with pytest.raises(PollSourceError):
        registry.register(GmailPollSource())
    report = registry.setup_report()
    assert {row['id'] for row in report} == {
        'gmail', 'google_drive', 'microsoft_graph_mail', 'slack', 'notion'}
    assert all(row['status'] == 'needs_setup' for row in report)
    assert registry.ready_ids() == []


def test_register_into_host_wires_poll_callbacks():
    registry = default_sources()
    host = _stub_host()
    assert register_into_host(registry, host) == 5
    assert set(host.registered) == {
        'gmail', 'google_drive', 'microsoft_graph_mail', 'slack', 'notion'}
    # كل callback يرجع قائمة (فارغة في وضع needs_setup) — صيغة المضيف نفسها
    for callback in host.registered.values():
        assert callback() == []
    with pytest.raises(PollSourceError):
        register_into_host(registry, None)


# --- كتالوج الأهداف الصادق ----------------------------------------------------------------------

def test_target_catalog_seeds_hub_without_fake_actions():
    hub = VeioIntegrationHub()
    rows = seed_target_catalog(hub)
    assert rows == len(TargetCatalogProvider().app_catalog())
    assert hub.catalog.search('gmail')
    assert hub.catalog.search('notion')
    # بلا أفعال وهمية: الكتالوج الصادق لا يعلن أفعالًا قبل تنفيذ الموصل
    assert hub.actions.count() == 0
    assert hub.triggers.list() == []
    assert all('provider' in row and 'app' in row
               for row in hub.catalog.search(''))


def test_target_catalog_requires_hub():
    with pytest.raises(PollSourceError):
        seed_target_catalog(None)
