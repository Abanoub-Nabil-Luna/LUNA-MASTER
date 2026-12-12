# -*- coding: utf-8 -*-
"""مصادر أحداث Poll لأول التطبيقات — P0-4/P1-11 فوق عقد ConnectorProvider.

الفجوة المتبقية من الدفعة 1 (تقرير Proactive Core §3 «ما لم يُنفذ»): موصلات
Gmail/Drive/Graph/Slack/Notion الفعلية لم تُبنَ لأنها تحتاج حسابات المستخدم
ومفاتيحه. هذه الوحدة تبني الطبقة الناقصة بنفس قواعد الدفعة 1:

- الشبكة والرموز **محقونة** (`fetch` / `token_resolver`) — بلا شبكة افتراضيًا،
  ولا سر خام في الذاكرة أو السجلات؛ أي خطأ مرصود يُنظَّف من الأسرار دائمًا.
- كل مصدر يرجع أحداثًا خامًا بصيغة BackgroundHost نفسها
  {source, kind, payload, external_id, occurred_at} — التطبيع وإزالة التكرار
  والنشر تبقى مسؤولية EventIntake حصريًا.
- الحالة **صادقة وقابلة للاستعلام** دائمًا: needs_setup / not_polled / ready /
  error — لا صمت ولا اختراع بيانات (نفس مبدأ تقارير NEEDS_SETUP).
- `TargetCatalogProvider`: كتالوج أول دفعة تطبيقات مستهدفة (تقرير البحث §4.3)
  يُسجَّل في VeioIntegrationHub كصفوف كتالوج صادقة — **بلا أفعال وهمية**:
  الموصل الذي لم يُنفَّذ بعد لا يعلن أفعالًا حتى يُبنى فعليًا.

ما لم تضفه هذه الوحدة عمدًا: OAuth الفعلي (يحتاج أسرار المستخدم)، وWebhook
receiver (يحتاج endpoint خارجي — والقرار المعماري في التقرير نفسه يمنع فتح
منافذ على جهاز المستخدم)، والأفعال الكتابية (تُبنى فوق صندوق الموافقات لاحقًا).
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any, Callable

from modules.foundation.secrets import scrub_text
from modules.integration.veio_connectors import ConnectorProvider

MAX_RESULTS_PER_POLL = 25
MAX_BODY_CHARS = 40000
LAST_ERROR_MAX = 300

# fetch(url, headers, body) -> (status, body_text) — body=None يعني GET.
FetchFn = Callable[[str, dict, str | None], tuple[int, str]]
TokenResolver = Callable[[str], str]


class PollSourceError(RuntimeError):
    pass


def _now_iso() -> str:
    return time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime())


class PollSource:
    """مصدر استقصاء واحد لخدمة خارجية — الشبكة والرموز محقونة والحالة صادقة."""

    id: str = ''
    display_name: str = ''
    docs_url: str = ''
    required_scopes: tuple = ()

    def __init__(self, *, fetch: FetchFn | None = None,
                 token_resolver: TokenResolver | None = None,
                 settings: dict | None = None):
        self._fetch = fetch
        self._token_resolver = token_resolver
        self.settings = dict(settings or {})
        self._lock = threading.RLock()
        self.last_status = 'not_polled'
        self.last_error = ''
        self.last_polled_at = ''
        self.total_events = 0

    # --- الحالة الصادقة -----------------------------------------------------------
    def status(self) -> dict:
        """حالة المصدر كما هي: ناقص الإعداد يعلن نفسه — لا تجميل."""
        with self._lock:
            missing: list[str] = []
            if self._fetch is None:
                missing.append('fetch')
            if self._token_resolver is None:
                missing.append('token_resolver')
            elif not str(self.settings.get('token_ref', '')).strip():
                missing.append('token_ref')
            state = 'needs_setup' if missing else self.last_status
            return {'id': self.id, 'display_name': self.display_name,
                    'status': state, 'missing': missing,
                    'last_error': self.last_error,
                    'last_polled_at': self.last_polled_at,
                    'total_events': self.total_events,
                    'docs_url': self.docs_url,
                    'required_scopes': list(self.required_scopes)}

    # --- الاستقصاء ------------------------------------------------------------------
    def poll(self) -> list[dict]:
        """دورة استقصاء واحدة — أحداث خام للـIntake؛ الخطأ مرصود لا صامت."""
        with self._lock:
            try:
                events = self._fetch_events()
                self.last_status = 'ready'
                self.last_error = ''
                self.total_events += len(events)
            except PollSourceError as exc:
                events = []
                self.last_status = 'error'
                self.last_error = scrub_text(str(exc), max_chars=LAST_ERROR_MAX)
            self.last_polled_at = _now_iso()
            return events

    # --- أدوات مشتركة للفئات الفرعية ---------------------------------------------------
    def _token(self) -> str:
        if self._token_resolver is None:
            raise PollSourceError(f'{self.id}: no token_resolver bound')
        token_ref = str(self.settings.get('token_ref', '')).strip()
        if not token_ref:
            raise PollSourceError(f'{self.id}: settings.token_ref is empty')
        try:
            token = str(self._token_resolver(token_ref) or '').strip()
        except Exception as exc:
            raise PollSourceError(
                f'{self.id}: token resolution failed: {exc!r}') from exc
        if not token:
            raise PollSourceError(f'{self.id}: resolved token is empty')
        return token

    def _request(self, url: str, headers: dict | None = None,
                 body: str | None = None) -> tuple[int, str]:
        if self._fetch is None:
            raise PollSourceError(
                f'{self.id}: no fetch bound — source is needs_setup')
        try:
            status, text = self._fetch(url, dict(headers or {}), body)
        except Exception as exc:
            raise PollSourceError(f'{self.id}: fetch failed: {exc!r}') from exc
        return int(status), str(text or '')[:MAX_BODY_CHARS]

    def _json_body(self, status: int, body: str) -> dict:
        if status != 200:
            raise PollSourceError(f'{self.id}: http {status}')
        try:
            data = json.loads(body)
        except ValueError as exc:
            raise PollSourceError(f'{self.id}: invalid JSON response') from exc
        if not isinstance(data, dict):
            raise PollSourceError(f'{self.id}: unexpected response shape')
        return data

    def _event(self, *, kind: str, external_id: str, payload: Any,
               occurred_at: str = '') -> dict:
        event = {'source': self.id, 'kind': kind, 'payload': payload,
                 'external_id': str(external_id)[:200]}
        if occurred_at:
            event['occurred_at'] = str(occurred_at)[:80]
        return event

    def _fetch_events(self) -> list[dict]:
        raise PollSourceError('poll source must implement _fetch_events()')


# --- المصادر الفعلية (قراءة فقط — الكتابة تمر لاحقًا عبر صندوق الموافقات) ---------------

GMAIL_LIST_URL = ('https://gmail.googleapis.com/gmail/v1/users/me/messages'
                  '?maxResults={max}&q=label%3AUNREAD')


class GmailPollSource(PollSource):
    """Gmail — الرسائل غير المقروءة عبر Gmail API (قراءة فقط، استدعاء واحد)."""

    id = 'gmail'
    display_name = 'Gmail'
    docs_url = 'https://developers.google.com/workspace/gmail/api/guides/push'
    required_scopes = ('https://www.googleapis.com/auth/gmail.readonly',)

    def _fetch_events(self) -> list[dict]:
        token = self._token()
        status, body = self._request(
            GMAIL_LIST_URL.format(max=MAX_RESULTS_PER_POLL),
            headers={'Authorization': f'Bearer {token}'})
        data = self._json_body(status, body)
        messages = data.get('messages') if isinstance(data, dict) else None
        events: list[dict] = []
        for item in (messages or [])[:MAX_RESULTS_PER_POLL]:
            if not isinstance(item, dict):
                continue
            mid = str(item.get('id', '')).strip()
            if not mid:
                continue
            events.append(self._event(
                kind='message.received', external_id=mid,
                payload={'message_id': mid,
                         'thread_id': str(item.get('threadId', ''))[:200]}))
        return events


DRIVE_FILES_URL = ('https://www.googleapis.com/drive/v3/files'
                   '?pageSize={max}&orderBy=modifiedTime%20desc'
                   '&fields=files(id%2Cname%2CmimeType%2CmodifiedTime)')


class GoogleDrivePollSource(PollSource):
    """Google Drive — أحدث الملفات المعدّلة؛ مفتاح التكرار مشتق من modifiedTime
    بحيث الملف نفسه بلا تغيير لا يُنتج حدثًا جديدًا."""

    id = 'google_drive'
    display_name = 'Google Drive'
    docs_url = 'https://developers.google.com/workspace/drive/api/guides/push'
    required_scopes = ('https://www.googleapis.com/auth/drive.readonly',)

    def _fetch_events(self) -> list[dict]:
        token = self._token()
        status, body = self._request(
            DRIVE_FILES_URL.format(max=MAX_RESULTS_PER_POLL),
            headers={'Authorization': f'Bearer {token}'})
        data = self._json_body(status, body)
        files = data.get('files') or []
        events: list[dict] = []
        for item in files[:MAX_RESULTS_PER_POLL]:
            if not isinstance(item, dict):
                continue
            fid = str(item.get('id', '')).strip()
            if not fid:
                continue
            modified = str(item.get('modifiedTime', ''))[:80]
            events.append(self._event(
                kind='file.changed', external_id=f'{fid}:{modified}',
                occurred_at=modified,
                payload={'file_id': fid,
                         'name': scrub_text(str(item.get('name', '')),
                                            max_chars=200),
                         'mime_type': str(item.get('mimeType', ''))[:100]}))
        return events


GRAPH_MESSAGES_URL = ('https://graph.microsoft.com/v1.0/me/mailFolders/Inbox'
                      '/messages?$top={max}'
                      '&$select=id%2Csubject%2Cfrom%2CreceivedDateTime'
                      '&$orderby=receivedDateTime%20desc')


class GraphMailPollSource(PollSource):
    """Outlook Mail عبر Microsoft Graph — أحدث رسائل البريد الوارد."""

    id = 'microsoft_graph_mail'
    display_name = 'Outlook Mail (Microsoft Graph)'
    docs_url = ('https://learn.microsoft.com/en-us/graph/'
                'outlook-change-notifications-overview')
    required_scopes = ('Mail.Read',)

    def _fetch_events(self) -> list[dict]:
        token = self._token()
        status, body = self._request(
            GRAPH_MESSAGES_URL.format(max=MAX_RESULTS_PER_POLL),
            headers={'Authorization': f'Bearer {token}'})
        data = self._json_body(status, body)
        messages = data.get('value') or []
        events: list[dict] = []
        for item in messages[:MAX_RESULTS_PER_POLL]:
            if not isinstance(item, dict):
                continue
            mid = str(item.get('id', '')).strip()
            if not mid:
                continue
            sender = ''
            sender_obj = item.get('from')
            if isinstance(sender_obj, dict):
                addr = sender_obj.get('emailAddress')
                if isinstance(addr, dict):
                    sender = str(addr.get('address', ''))[:200]
            events.append(self._event(
                kind='message.received', external_id=mid,
                occurred_at=str(item.get('receivedDateTime', ''))[:80],
                payload={'message_id': mid,
                         'subject': scrub_text(str(item.get('subject', '')),
                                               max_chars=200),
                         'from': sender}))
        return events


SLACK_HISTORY_URL = ('https://slack.com/api/conversations.history'
                     '?channel={channel}&limit={max}')


class SlackPollSource(PollSource):
    """Slack — آخر رسائل قناة واحدة؛ settings.channel مطلوب بلا افتراض."""

    id = 'slack'
    display_name = 'Slack'
    docs_url = 'https://api.slack.com/methods/conversations.history'
    required_scopes = ('channels:history',)

    def _fetch_events(self) -> list[dict]:
        token = self._token()
        channel = str(self.settings.get('channel', '')).strip()
        if not channel:
            raise PollSourceError('slack: settings.channel is required')
        status, body = self._request(
            SLACK_HISTORY_URL.format(channel=channel, max=MAX_RESULTS_PER_POLL),
            headers={'Authorization': f'Bearer {token}'})
        data = self._json_body(status, body)
        if str(data.get('ok', '')) != 'True':
            raise PollSourceError(
                f"slack: api error {str(data.get('error', 'unknown'))[:100]}")
        messages = data.get('messages') or []
        events: list[dict] = []
        for item in messages[:MAX_RESULTS_PER_POLL]:
            if not isinstance(item, dict):
                continue
            ts = str(item.get('ts', '')).strip()
            if not ts:
                continue
            events.append(self._event(
                kind='message.received', external_id=f'{channel}:{ts}',
                payload={'channel': channel, 'ts': ts,
                         'text': scrub_text(str(item.get('text', '')),
                                            max_chars=1000)}))
        return events


NOTION_SEARCH_URL = 'https://api.notion.com/v1/search'
NOTION_VERSION = '2022-06-28'


class NotionPollSource(PollSource):
    """Notion — أحدث الصفحات وقواعد البيانات عبر search API (POST)."""

    id = 'notion'
    display_name = 'Notion'
    docs_url = 'https://developers.notion.com/reference/post-search'
    required_scopes = ('read content',)

    def _fetch_events(self) -> list[dict]:
        token = self._token()
        status, body = self._request(
            NOTION_SEARCH_URL,
            headers={'Authorization': f'Bearer {token}',
                     'Notion-Version': NOTION_VERSION,
                     'Content-Type': 'application/json'},
            body=json.dumps({'page_size': MAX_RESULTS_PER_POLL}))
        data = self._json_body(status, body)
        results = data.get('results') or []
        events: list[dict] = []
        for item in results[:MAX_RESULTS_PER_POLL]:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get('id', '')).strip()
            if not item_id:
                continue
            events.append(self._event(
                kind='document.updated', external_id=item_id,
                occurred_at=str(item.get('last_edited_time', ''))[:80],
                payload={'object': str(item.get('object', ''))[:40],
                         'item_id': item_id}))
        return events


# --- السجل والربط بالمضيف ---------------------------------------------------------------

class SourceRegistry:
    """سجل المصادر — تسجيل فريد ومصفوفة صدق واحدة لكل ما يمكن مراقبته."""

    def __init__(self):
        self._lock = threading.RLock()
        self._sources: dict[str, PollSource] = {}

    def register(self, source: PollSource) -> None:
        if not isinstance(source, PollSource) or not str(source.id or '').strip():
            raise PollSourceError('source requires a non-empty id')
        with self._lock:
            if source.id in self._sources:
                raise PollSourceError(f'source already registered: {source.id}')
            self._sources[source.id] = source

    def get(self, source_id: str) -> PollSource | None:
        with self._lock:
            return self._sources.get(str(source_id))

    def sources(self) -> list[PollSource]:
        with self._lock:
            return [self._sources[key] for key in sorted(self._sources)]

    def setup_report(self) -> list[dict]:
        """مصفوفة صدق — كل مصدر بحالته الحقيقية، بلا تجميل."""
        return [source.status() for source in self.sources()]

    def ready_ids(self) -> list[str]:
        return [row['id'] for row in self.setup_report() if row['status'] == 'ready']


def default_sources() -> SourceRegistry:
    """الدفعة الأولى الموثقة: Gmail وDrive وGraph وSlack وNotion — كلها
    needs_setup حتى يربط المستخدم حساباته (fetch/token_resolver)."""
    registry = SourceRegistry()
    for source in (GmailPollSource(), GoogleDrivePollSource(),
                   GraphMailPollSource(), SlackPollSource(), NotionPollSource()):
        registry.register(source)
    return registry


def register_into_host(registry: SourceRegistry, host: Any) -> int:
    """يربط كل مصدر بالمضيف كـpoll source — دورة المضيف تستدعي poll() مباشرة،
    والشبكة تبقى داخل المصدر نفسه."""
    if host is None or not hasattr(host, 'register_poll_source'):
        raise PollSourceError('host with register_poll_source() is required')
    count = 0
    for source in registry.sources():
        host.register_poll_source(source.id, source.poll)
        count += 1
    return count


# --- كتالوج الأهداف الصادق (أول دفعة من تقرير البحث §4.3) --------------------------------

# الحالة داخل الوصف لأن مخطط صفوف AppCatalog الحالي (app/description/provider)
# هو العقد المركزي — لا حقل جديد يخالفه.
TARGET_CATALOG: tuple[dict, ...] = (
    {'app': 'Gmail',
     'description': '[جاهز كمصدر poll] يحتاج token_ref (gmail.readonly)'},
    {'app': 'Google Drive',
     'description': '[جاهز كمصدر poll] يحتاج token_ref (drive.readonly)'},
    {'app': 'Outlook Mail (Microsoft Graph)',
     'description': '[جاهز كمصدر poll] يحتاج token_ref (Mail.Read)'},
    {'app': 'Slack',
     'description': '[جاهز كمصدر poll] يحتاج token_ref وchannel'},
    {'app': 'Notion',
     'description': '[جاهز كمصدر poll] يحتاج token_ref'},
    {'app': 'Google Calendar',
     'description': '[موجود] موصل قراءة في luna_google_calendar'},
    {'app': 'GitHub',
     'description': '[موجود] عميل REST قراءة في luna_integrations'},
    {'app': 'Google Docs', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Google Sheets', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Outlook Calendar',
     'description': '[يحتاج إعداد] عبر Microsoft Graph — غير منفذ بعد'},
    {'app': 'OneDrive', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Microsoft Teams', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Discord', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Telegram', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Trello', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Linear', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Dropbox', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Zoom', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Canva', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Figma', 'description': '[يحتاج إعداد] غير منفذ بعد'},
    {'app': 'Stripe (قراءة فقط)',
     'description': '[يحتاج إعداد] قراءة أولًا ثم كتابة بموافقات'},
    {'app': 'Home Assistant', 'description': '[يحتاج إعداد] عبر API المحلي'},
)


class TargetCatalogProvider(ConnectorProvider):
    """كتالوج الأهداف كـProvider — صفوف كتالوج فقط: بلا actions وبلا triggers،
    فلا فعل وهمي قابل للاستدعاء قبل أن يُبنى الموصل الفعلي."""

    id = 'veio_target_catalog'
    display_name = 'VEIO Target Apps (أول دفعة)'

    def app_catalog(self) -> list[dict]:
        return [{'app': row['app'], 'description': row['description'],
                 'provider': self.id} for row in TARGET_CATALOG]


def seed_target_catalog(hub: Any) -> int:
    """يسجل كتالوج الأهداف في Hub — صفوف كتالوج صادقة قابلة للبحث."""
    if hub is None or not hasattr(hub, 'register_provider'):
        raise PollSourceError('VeioIntegrationHub is required')
    return int(hub.register_provider(TargetCatalogProvider())['catalog_rows'])
