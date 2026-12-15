# -*- coding: utf-8 -*-
"""حارسة الصلاحيات/الموافقات + السجلات المنظمة + تحقق الإعدادات + الترحيلات + الأمثلة."""
from __future__ import annotations

import io
import json
import sqlite3

import pytest

from modules.foundation.config import load_validated_config, validate_config
from modules.foundation.db_migrations import Migration, MigrationError, apply_migrations, current_version
from modules.foundation.examples import (
    BrowserAutomationContract, EchoProvider, ShortTermMemory,
    example_browser_manifest, example_memory_manifest, example_provider_manifest,
)
from modules.foundation.logging_setup import StructuredLogger, get_logger, is_valid_error_code, redact, reset_loggers
from modules.foundation.permissions import (
    APPROVAL_REQUIRED, FS_WRITE, NETWORK, PermissionDenied, PermissionManager, RISK_LEVELS, SHELL,
)


# --- Permissions / Approvals ---------------------------------------------------

def test_low_risk_actions_allowed_by_default():
    pm = PermissionManager()
    pm.authorize('fs_read')  # لا يرفع


def test_critical_actions_require_approval():
    pm = PermissionManager()
    assert SHELL in APPROVAL_REQUIRED
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL, 'تشغيل أمر')


def test_session_grant_allows_and_revoke_blocks():
    pm = PermissionManager()
    approval = pm.grant_session(SHELL, 'جلسة تنظيف مؤقتة')
    pm.authorize(SHELL)
    assert pm.approvals.revoke(approval.id, 'غيّر رأيه')
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL)


def test_once_approval_is_consumed():
    pm = PermissionManager()
    pm.approvals.grant(NETWORK, 'طلب شبكة واحد', scope='once')
    assert pm.is_allowed(NETWORK) is True
    assert pm.is_allowed(NETWORK) is False


def test_bound_once_approval_only_matches_its_exact_operation():
    pm = PermissionManager()
    expected = "MCP server context7: tools/list"
    pm.approvals.grant(NETWORK, expected, scope="once", bind_description=True)

    assert pm.is_allowed(NETWORK, "MCP server graphify: tools/list") is False
    assert pm.is_allowed(NETWORK, expected) is True
    assert pm.is_allowed(NETWORK, expected) is False


def test_authorize_enforces_bound_once_approval_description():
    pm = PermissionManager()
    expected = "write file: notes.txt [action:abc123]"
    pm.approvals.grant(FS_WRITE, expected, scope="once", bind_description=True)

    with pytest.raises(PermissionDenied):
        pm.authorize(FS_WRITE, "write file: other.txt [action:def456]")

    # A mismatched attempt must not consume the one-time approval.
    pm.authorize(FS_WRITE, expected)
    with pytest.raises(PermissionDenied):
        pm.authorize(FS_WRITE, expected)


def test_authorize_without_description_cannot_consume_bound_approval():
    pm = PermissionManager()
    expected = "write file: notes.txt [action:abc123]"
    pm.approvals.grant(FS_WRITE, expected, scope="once", bind_description=True)

    with pytest.raises(PermissionDenied):
        pm.authorize(FS_WRITE)

    # Supplying the exact action is still accepted exactly once.
    pm.authorize(FS_WRITE, expected)
    with pytest.raises(PermissionDenied):
        pm.authorize(FS_WRITE, expected)


def test_ttl_expiry_blocks_approval():
    # ملاحظة تحصين: TTL سالب لم يعد مقبولًا إطلاقًا (ValueError) — الانتهاء يُختبر
    # بمهلة موجبة صغيرة ثم انتظار حقيقي بدل الحيلة السابقة.
    import time
    pm = PermissionManager()
    pm.approvals.grant(FS_WRITE, 'موافقة منتهية', ttl_minutes=0.0001)
    time.sleep(0.05)
    with pytest.raises(PermissionDenied):
        pm.authorize(FS_WRITE)


def test_reset_session_revokes_everything():
    pm = PermissionManager()
    pm.grant_session(SHELL, 'x')
    pm.grant_session(NETWORK, 'y')
    pm.reset_session()
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL)
    with pytest.raises(PermissionDenied):
        pm.authorize(NETWORK)


def test_audit_log_records_grant_and_revoke():
    pm = PermissionManager()
    approval = pm.grant_session(SHELL, 'وصف الفعل')
    pm.approvals.revoke(approval.id, 'سبب')
    actions = [entry[1] for entry in pm.approvals.audit_log()]
    assert 'granted' in actions and 'revoked' in actions


def test_risk_levels_cover_all_permission_levels():
    from modules.foundation.contracts import PERMISSION_LEVELS
    assert set(RISK_LEVELS) == set(PERMISSION_LEVELS)


def test_unknown_permission_raises():
    pm = PermissionManager()
    with pytest.raises(ValueError):
        pm.is_allowed('root')


# --- Structured logging ----------------------------------------------------------

def _capture_logger() -> tuple:
    stream = io.StringIO()
    logger = StructuredLogger('test', stream=stream)
    return logger, stream


def test_log_line_is_valid_json_with_timestamp():
    logger, stream = _capture_logger()
    logger.info('مرحبا', module='x')
    record = json.loads(stream.getvalue().strip())
    assert record['level'] == 'INFO'
    assert record['logger'] == 'test'
    assert 'ts' in record


def test_error_requires_valid_error_code_format():
    logger, stream = _capture_logger()
    logger.error('فشل الاتصال', error_code='PROVIDER_TIMEOUT', provider='groq')
    record = json.loads(stream.getvalue().strip())
    assert record['error_code'] == 'PROVIDER_TIMEOUT'
    with pytest.raises(ValueError):
        logger.error('x', error_code='bad code')


def test_secrets_are_redacted():
    logger, stream = _capture_logger()
    logger.info('المفتاح sk-abcdef1234567890 لا يظهر')
    assert 'sk-abcdef1234567890' not in stream.getvalue()
    assert '[REDACTED]' in stream.getvalue()
    assert redact('api_key=supersecret123') != 'api_key=supersecret123'


def test_error_code_validator():
    assert is_valid_error_code('PROVIDER_TIMEOUT')
    assert is_valid_error_code('TASK_APPROVAL_DENIED')
    assert not is_valid_error_code('single')
    assert not is_valid_error_code('lower_case')


def test_shared_logger_is_singleton_per_name():
    reset_loggers()
    assert get_logger('a') is get_logger('a')
    reset_loggers()


# --- Config validation -------------------------------------------------------------

def test_validate_config_applies_defaults_and_reports_missing_required():
    schema = {
        'name': {'type': 'str', 'required': True},
        'retries': {'type': 'int', 'default': 3, 'min': 0, 'max': 10},
        'mode': {'type': 'str', 'choices': ('fast', 'safe'), 'default': 'safe'},
    }
    clean, errors = validate_config(schema, {'name': 'x'})
    assert errors == []
    assert clean == {'name': 'x', 'retries': 3, 'mode': 'safe'}

    clean, errors = validate_config(schema, {'retries': 99})
    assert any('required' in e for e in errors)
    assert any('max' in e for e in errors)


def test_validate_config_flags_unknown_keys_and_bad_types():
    schema = {'a': {'type': 'int'}}
    clean, errors = validate_config(schema, {'a': 'not-int', 'zzz': 1})
    assert any('expected int' in e for e in errors)
    assert any('unknown key' in e for e in errors)


def test_load_validated_config_from_missing_file_gives_defaults(tmp_path):
    schema = {'k': {'type': 'str', 'default': 'v'}}
    clean, errors = load_validated_config(tmp_path / 'missing.json', schema)
    assert clean == {'k': 'v'} and errors == []


def test_load_validated_config_from_broken_json_reports_error(tmp_path):
    bad = tmp_path / 'bad.json'
    bad.write_text('{not json', encoding='utf-8')
    clean, errors = load_validated_config(bad, {})
    assert clean == {} and any('file error' in e for e in errors)


# --- DB migrations -------------------------------------------------------------------

def test_migrations_apply_in_order_and_record_version():
    conn = sqlite3.connect(':memory:')
    m1 = Migration(1, 'create notes', lambda c: c.execute('CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)'))
    m2 = Migration(2, 'add index', lambda c: c.execute('CREATE INDEX idx_notes ON notes(body)'))
    assert apply_migrations(conn, [m2, m1]) == 2
    assert current_version(conn) == 2
    # إعادة التطبيق = لا شيء
    assert apply_migrations(conn, [m1, m2]) == 0


def test_failed_migration_rolls_back_completely():
    conn = sqlite3.connect(':memory:')

    def bad_apply(c):
        c.execute('CREATE TABLE will_rollback (id INTEGER)')
        raise RuntimeError('boom mid-migration')

    m1 = Migration(1, 'good', lambda c: c.execute('CREATE TABLE ok (id INTEGER)'))
    m2 = Migration(2, 'bad', bad_apply)
    with pytest.raises(MigrationError, match='boom'):
        apply_migrations(conn, [m1, m2])
    assert current_version(conn) == 1
    # الجدول الذي فشل ترحيله لم يبقَ منه أثر (التراجع كامل)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert 'will_rollback' not in tables


def test_migration_gap_is_rejected():
    conn = sqlite3.connect(':memory:')
    m2 = Migration(2, 'skips v1', lambda c: None)
    with pytest.raises(MigrationError, match='gap'):
        apply_migrations(conn, [m2])


def test_duplicate_version_rejected():
    conn = sqlite3.connect(':memory:')
    with pytest.raises(MigrationError, match='duplicate'):
        apply_migrations(conn, [Migration(1, 'a', lambda c: None), Migration(1, 'b', lambda c: None)])


# --- الأمثلة المرجعية -----------------------------------------------------------------

def test_echo_provider_responds():
    provider = EchoProvider()
    reply = provider.respond([{'role': 'user', 'content': 'سلام'}])
    assert reply == {
        'content': 'سلام', 'role': 'assistant', 'model': 'echo-sample',
        'usage': {'prompt_tokens': 0, 'completion_tokens': 0}, 'provider': 'echo-sample',
    }
    assert provider.capabilities() == {'streaming': False, 'tools': False, 'vision': False}
    with pytest.raises(ValueError):
        provider.respond([])


def test_short_term_memory_roundtrip():
    memory = ShortTermMemory(capacity=2)
    memory.remember('a', '1'); memory.remember('b', '2'); memory.remember('c', '3')
    assert memory.recall('c') == '3'
    assert memory.recall('a') == ''        # أُزيلت بالحد الأقصى
    assert memory.recall('b', 'لا شيء') == '2'
    memory.remember('b', '2-جديد')          # تحديث نفس المفتاح
    assert memory.recall('b') == '2-جديد'
    assert memory.forget('b') is True
    assert memory.forget('غير موجود') is False


def test_browser_contract_is_not_implemented():
    contract = BrowserAutomationContract()
    assert example_browser_manifest.implementation_status == 'CONTRACT_ONLY'
    with pytest.raises(NotImplementedError):
        contract.open('https://example.com')
    with pytest.raises(NotImplementedError):
        contract.extract_text()


def test_example_manifests_are_valid():
    for manifest in (example_provider_manifest, example_memory_manifest, example_browser_manifest):
        assert validate_errors(manifest) == []


def validate_errors(manifest):
    from modules.foundation.contracts import validate_manifest
    return validate_manifest(manifest)


def test_computer_control_permissions_are_split_into_categories():
    from modules.foundation.contracts import PERMISSION_LEVELS
    from modules.foundation.permissions import (
        COMPUTER_CONTROL_CATEGORIES,
        COMPUTER_FILES,
        COMPUTER_INPUT,
        COMPUTER_POWER,
        COMPUTER_SCREEN,
        computer_permission_for,
    )

    assert set(COMPUTER_CONTROL_CATEGORIES) == {
        COMPUTER_FILES, COMPUTER_INPUT, COMPUTER_POWER, COMPUTER_SCREEN}
    for category in COMPUTER_CONTROL_CATEGORIES:
        assert category in PERMISSION_LEVELS

    assert computer_permission_for('screenshot') == COMPUTER_SCREEN
    assert computer_permission_for('read_screen') == COMPUTER_SCREEN
    assert computer_permission_for('click') == COMPUTER_INPUT
    assert computer_permission_for('set_text') == COMPUTER_INPUT
    assert computer_permission_for('send_keys') == COMPUTER_INPUT
    assert computer_permission_for('delete_file') == COMPUTER_FILES
    assert computer_permission_for('shutdown') == COMPUTER_POWER
    assert computer_permission_for('restart') == COMPUTER_POWER
    assert computer_permission_for('launch_app') == 'app_control'  # غير معروف = الفئة العامة
    assert computer_permission_for('') == 'app_control'


def test_computer_power_is_critical_and_never_default_allowed():
    pm = PermissionManager()
    assert pm.risk_of('computer_power') == 'critical'
    assert not pm.is_allowed('computer_power', 'shutdown request')
    assert pm.risk_of('computer_input') == 'high'
    assert not pm.is_allowed('computer_input', 'unapproved click')
    with pytest.raises(ValueError):
        pm.is_allowed('computer_unknown', 'x')



@pytest.mark.parametrize(
    "migration",
    [
        Migration(True, "boolean version", lambda conn: None),
        Migration(0, "zero version", lambda conn: None),
        Migration(-1, "negative version", lambda conn: None),
        Migration(1, "", lambda conn: None),
        Migration(1, "non callable", None),
    ],
)
def test_migration_engine_rejects_malformed_migration_contracts(migration):
    conn = sqlite3.connect(":memory:")
    with pytest.raises(MigrationError):
        apply_migrations(conn, [migration])
    assert conn.execute(
        "SELECT name FROM sqlite_master WHERE name='schema_version'"
    ).fetchone() is None


def test_migration_engine_rejects_non_migration_items_and_unbounded_lists():
    with pytest.raises(MigrationError, match="Migration instance"):
        apply_migrations(sqlite3.connect(":memory:"), [object()])
    with pytest.raises(MigrationError, match="limit"):
        apply_migrations(
            sqlite3.connect(":memory:"),
            [Migration(index + 1, "noop", lambda conn: None) for index in range(1001)],
        )


def test_migration_engine_rejects_existing_caller_transaction_without_touching_it():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE caller_work (id INTEGER)")
    conn.execute("INSERT INTO caller_work (id) VALUES (1)")
    assert conn.in_transaction
    previous_isolation = conn.isolation_level
    with pytest.raises(MigrationError, match="active transaction"):
        apply_migrations(conn, [])
    assert conn.in_transaction
    assert conn.isolation_level == previous_isolation
    conn.rollback()


def test_migration_engine_restores_original_connection_isolation_level():
    conn = sqlite3.connect(":memory:")
    conn.isolation_level = "IMMEDIATE"
    migration = Migration(1, "create sample", lambda db: db.execute("CREATE TABLE sample (id INTEGER)"))
    assert apply_migrations(conn, [migration]) == 1
    assert conn.isolation_level == "IMMEDIATE"
    assert conn.in_transaction is False


def test_migration_engine_rejects_corrupt_non_contiguous_schema_history():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE schema_version (version INTEGER NOT NULL, applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.execute("INSERT INTO schema_version (version) VALUES (0)")
    conn.execute("INSERT INTO schema_version (version) VALUES (2)")
    conn.commit()
    with pytest.raises(MigrationError, match="contiguous"):
        current_version(conn)



def test_current_version_initialization_does_not_leave_implicit_transaction_open():
    conn = sqlite3.connect(":memory:")
    assert conn.in_transaction is False
    assert current_version(conn) == 0
    assert conn.in_transaction is False


def test_migration_engine_rejects_versions_outside_sqlite_integer_range():
    conn = sqlite3.connect(":memory:")
    migration = Migration((1 << 63), "too large", lambda db: None)
    with pytest.raises(MigrationError, match="positive integer"):
        apply_migrations(conn, [migration])
    assert conn.execute(
        "SELECT name FROM sqlite_master WHERE name='schema_version'"
    ).fetchone() is None


def test_failed_migration_error_redacts_sensitive_name_and_exception():
    conn = sqlite3.connect(":memory:")
    secret = "ghp_" + "K" * 24
    migration = Migration(
        1,
        f"api_key={secret}",
        lambda db: (_ for _ in ()).throw(RuntimeError(f"token={secret}")),
    )
    with pytest.raises(MigrationError) as caught:
        apply_migrations(conn, [migration])
    assert secret not in str(caught.value)
    assert "[redacted]" in str(caught.value).lower()
    assert caught.value.__suppress_context__ is True


def test_migration_engine_rejects_incompatible_version_table_schema():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE schema_version (version TEXT NOT NULL, applied_at TEXT NOT NULL)")
    conn.commit()
    with pytest.raises(MigrationError, match="incompatible schema"):
        current_version(conn)


def test_structured_loggers_share_path_lock_and_write_complete_jsonl_records(tmp_path):
    import json
    import threading
    from modules.foundation.logging_setup import StructuredLogger

    path = tmp_path / "shared.jsonl"
    first = StructuredLogger("phase1.first", path=str(path))
    second = StructuredLogger("phase1.second", path=str(path))

    def write(logger, prefix):
        for index in range(60):
            logger.info(f"{prefix}-{index}", sequence=index)

    threads = [
        threading.Thread(target=write, args=(first, "a")),
        threading.Thread(target=write, args=(second, "b")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    first.close()
    second.close()

    lines = path.read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines]
    assert len(records) == 120
    assert len({record["message"] for record in records}) == 120


def test_structured_logger_bounds_messages_fields_and_field_count():
    import io
    import json
    from modules.foundation.logging_setup import (
        _MAX_LOG_FIELD_CHARS,
        _MAX_LOG_FIELDS,
        _MAX_LOG_MESSAGE_CHARS,
        StructuredLogger,
    )

    stream = io.StringIO()
    logger = StructuredLogger("bounded", stream=stream)
    logger.info("m" * (_MAX_LOG_FIELD_CHARS * 3), **{
        f"field_{index}": "x" * (_MAX_LOG_FIELD_CHARS * 3)
        for index in range(_MAX_LOG_FIELDS + 6)
    })
    record = json.loads(stream.getvalue())
    assert len(record["message"]) <= _MAX_LOG_MESSAGE_CHARS
    assert len(record["fields"]) == _MAX_LOG_FIELDS
    assert record["fields_truncated"] == 6
    assert all(len(value) <= _MAX_LOG_FIELD_CHARS for value in record["fields"].values())


def test_structured_logger_fails_closed_when_redactor_is_unavailable(monkeypatch):
    import modules.foundation.logging_setup as logging_setup

    monkeypatch.setattr(
        logging_setup, "scrub_text",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("unavailable")),
    )
    assert logging_setup.redact("private token") == "[REDACTION_UNAVAILABLE]"
