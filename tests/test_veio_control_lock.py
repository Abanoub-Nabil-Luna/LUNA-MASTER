# -*- coding: utf-8 -*-
"""اختبارات المرحلة 6: القفل المشترك للتحكم + الواجهة الموحدة + إخضاع المحركات الموجودة."""
import threading
import time

import pytest

from modules.core.features.veio_control_lock import (
    CONTROL_LOCK,
    ComputerControlFacade,
    ControlLock,
    ControlLockBusy,
    with_control_lock,
)


# ---------------------------------------------------------------- ControlLock
def test_lock_is_exclusive_and_reports_holder():
    lock = ControlLock(default_timeout=0.05)
    held = lock.acquire('visual_agent')
    assert held['owner'] == 'visual_agent'
    # نفس الـthread يعيد الدخول (عقد nested sessions)؛ الحصرية عبر الـthreads.
    errors = []

    def competing():
        try:
            lock.acquire('uia_agent')
        except ControlLockBusy as exc:
            assert exc.holder.get('owner') == 'visual_agent'
            assert 'visual_agent' in str(exc)
            errors.append('busy')
        else:
            errors.append('acquired')

    thread = threading.Thread(target=competing)
    thread.start()
    thread.join(timeout=2)
    assert not thread.is_alive()
    assert errors == ['busy']
    assert lock.release('visual_agent') is True
    assert lock.stats()['locked'] is False


def test_release_only_by_current_owner():
    lock = ControlLock(default_timeout=0.05)
    lock.acquire('uia_agent')
    assert lock.release('visual_agent') is False
    assert lock.stats()['locked'] is True
    assert lock.release('uia_agent') is True


def test_hold_context_releases_even_on_exception():
    lock = ControlLock(default_timeout=0.05)
    with pytest.raises(RuntimeError):
        with lock.hold('visual_agent'):
            raise RuntimeError('تعطل وكيل أثناء التحكم')
    assert lock.stats()['locked'] is False


def test_stale_takeover_prevents_stuck_ui():
    lock = ControlLock(default_timeout=0.2, max_hold_seconds=1.0)

    def hold_forever():
        lock.acquire('broken_agent', timeout=0.5)
        # يحاكي وكيلًا تعطل دون تحرير القفل — يبقى حاملًا حتى الاستيلاء اليتيم.
        import threading as _t
        _t.Event().wait()

    thread = threading.Thread(target=hold_forever, daemon=True)
    thread.start()
    time.sleep(0.2)
    held = lock.acquire('visual_agent', timeout=1.0)
    assert held['owner'] == 'visual_agent'
    notes = [row.get('note', '') for row in lock.stats()['history']]
    assert any('stale_takeover_by:visual_agent' in note for note in notes)
    lock.release('visual_agent')


def test_stats_records_history():
    lock = ControlLock(default_timeout=0.05)
    lock.acquire('uia_agent')
    lock.release('uia_agent')
    stats = lock.stats()
    assert stats['locked'] is False
    assert any(row['owner'] == 'uia_agent' for row in stats['history'])


def test_with_control_lock_decorator_wraps_existing_engine():
    class FakeEngine:
        @with_control_lock('visual_agent')
        def click(self, x, y):
            assert CONTROL_LOCK.holder()['owner'] == 'visual_agent'
            return 'clicked'

    engine = FakeEngine()
    assert engine.click(1, 2) == 'clicked'
    assert CONTROL_LOCK.stats()['locked'] is False


def test_decorator_blocks_second_agent_while_holding():
    errors = []

    class FakeEngine:
        @with_control_lock('visual_agent')
        def click(self):
            time.sleep(0.3)
            return 'clicked'

    engine = FakeEngine()
    result = {}

    def runner():
        result['value'] = engine.click()

    thread = threading.Thread(target=runner)
    thread.start()
    time.sleep(0.05)
    try:
        CONTROL_LOCK.acquire('uia_agent', timeout=0.1)
        errors.append('acquire should have failed')
    except ControlLockBusy:
        pass
    thread.join()
    assert result['value'] == 'clicked'
    assert errors == []
    CONTROL_LOCK.release('visual_agent')


# ---------------------------------------------------------------- الواجهة الموحدة
def test_facade_execute_ok_with_verification():
    facade = ComputerControlFacade(lock=ControlLock(default_timeout=0.1))
    calls = []

    def handler(action, kwargs):
        calls.append((action, dict(kwargs)))
        return {'clicked': True}

    facade.register('uia', handler)
    outcome = facade.execute('invoke', steps=[{'title': 'OK'}], verify=lambda r: r['clicked'])
    assert outcome['status'] == 'ok'
    assert outcome['verified'] is True
    assert outcome['attempts'] == 1
    assert calls == [('invoke', {'steps': [{'title': 'OK'}]})]
    assert facade.lock.stats()['locked'] is False


def test_facade_unverified_action_never_claims_success():
    facade = ComputerControlFacade(lock=ControlLock(default_timeout=0.1))
    facade.register('uia', lambda action, kwargs: {'state': 'unchanged'})
    outcome = facade.execute('invoke', verify=lambda r: r['state'] == 'changed', retries=1)
    assert outcome['status'] == 'verify_failed'
    assert outcome['verified'] is False
    assert outcome['attempts'] == 2


def test_facade_unavailable_engine_reports_honestly():
    facade = ComputerControlFacade(lock=ControlLock(default_timeout=0.1))
    outcome = facade.execute('invoke', engine='office')
    assert outcome == {'status': 'unavailable', 'verified': False, 'attempts': 0,
                       'detail': 'المحرك غير متاح: office'}


def test_facade_busy_reports_holder_and_does_not_retry_forever():
    lock = ControlLock(default_timeout=0.2)
    facade = ComputerControlFacade(lock=lock)
    facade.register('uia', lambda action, kwargs: 'done')
    lock.acquire('visual_agent')
    outcomes = []

    def execute_remote():
        outcomes.append(facade.execute('invoke', owner='uia_agent', acquire_timeout=0.1))

    thread = threading.Thread(target=execute_remote)
    thread.start()
    thread.join(timeout=2)
    assert not thread.is_alive()
    outcome = outcomes[0]
    assert outcome['status'] == 'busy'
    assert outcome['holder']['owner'] == 'visual_agent'
    lock.release('visual_agent')


def test_facade_capabilities_are_honest():
    facade = ComputerControlFacade(lock=ControlLock(default_timeout=0.05))
    facade.register('uia', lambda action, kwargs: '', lambda: (True, ''))
    facade.register('visual', None, lambda: (True, 'يُستهلك من مساره الحي'))
    caps = facade.capabilities()
    assert caps['uia'] == {'available': True, 'reason': '', 'registered': True}
    assert caps['visual']['available'] is False
    assert caps['visual']['registered'] is False
    assert caps['office']['available'] is False


def test_facade_availability_only_registration():
    facade = ComputerControlFacade(lock=ControlLock(default_timeout=0.05))
    facade.register('browser', None, lambda: (True, 'browser'))
    assert facade._handlers.get('browser') is None
    assert facade._availability['browser']()[0] is True


# ---------------------------------------------------------------- المحرك الموجود
def test_windows_native_actions_go_through_shared_lock():
    from modules.core.agents import loky_windows_native as lwn

    control = object.__new__(lwn.WindowsNativeControl)
    control._title = 'Test Window'
    focused = []

    class FakeWin:
        def set_focus(self):
            focused.append(CONTROL_LOCK.holder())

        def is_active(self):
            return True

    control._win = FakeWin()
    original_gate = lwn._require_gate
    original_audit = lwn._audit
    original_timeout = CONTROL_LOCK.default_timeout
    lwn._require_gate = lambda *a, **k: None
    lwn._audit = lambda *a, **k: None
    CONTROL_LOCK.default_timeout = 0.2
    try:
        control.activate_window()
        assert focused and focused[0]['owner'] == 'uia_agent'
        notes = [row['note'] for row in CONTROL_LOCK.stats()['history']]
        assert 'released' in notes

        CONTROL_LOCK.acquire('visual_agent')
        errors = []

        def blocked():
            try:
                control.activate_window()
            except ControlLockBusy:
                errors.append('busy')

        thread = threading.Thread(target=blocked)
        thread.start()
        thread.join(timeout=5)
        assert errors == ['busy']
        CONTROL_LOCK.release('visual_agent')
    finally:
        lwn._require_gate = original_gate
        lwn._audit = original_audit
        CONTROL_LOCK.default_timeout = original_timeout


def test_visual_agent_driver_is_locked_too():
    from modules.core.agents import loky_computer_agent as lca

    names = ('click', 'drag', 'scroll', 'hotkey', 'type_text')
    driver = object.__new__(lca.PyAutoGuiDriver)
    for name in names:
        method = getattr(type(driver), name, None)
        assert method is not None, name
        wrapped = getattr(method, '__wrapped__', None)
        assert wrapped is not None, f'{name} غير مُخضع للقفل المشترك'


def test_agent_tools_expose_unified_control_status():
    from modules.services.agent_tools import _get_computer_control_facade

    facade = _get_computer_control_facade()
    caps = facade.capabilities()
    assert caps['uia']['registered'] is True
    assert facade.lock is CONTROL_LOCK
    assert 'browser' in caps and 'visual' in caps



def test_nested_sessions_reenter_shared_lock_for_same_thread():
    lock = ControlLock(default_timeout=0.05)
    with lock.session("computer_agent", timeout=0.05, ttl=600):
        assert lock.stats()["holder"]["owner"] == "computer_agent"
        with lock.hold("visual_agent", timeout=0.05):
            assert lock.stats()["holder"]["owner"] == "computer_agent"
            with lock.session("uia_agent", timeout=0.05):
                assert lock.stats()["locked"] is True
        assert lock.stats()["locked"] is True
    assert lock.stats()["locked"] is False


def test_nested_session_keeps_outer_ttl_and_other_threads_stay_blocked():
    lock = ControlLock(default_timeout=0.05, max_hold_seconds=1.0)
    with lock.session("long_agent", timeout=0.05, ttl=5.0):
        failures = []
        def competing_agent():
            try:
                lock.acquire("other_agent", timeout=0.05)
            except ControlLockBusy:
                failures.append("blocked")
        thread = threading.Thread(target=competing_agent)
        thread.start()
        thread.join(timeout=2)
        assert not thread.is_alive()
        assert failures == ["blocked"]
    assert lock.stats()["locked"] is False
