# -*- coding: utf-8 -*-
"""حارسة ناقل الأحداث + دورة حياة المهمة الموحدة."""
from __future__ import annotations

import threading

import pytest

from modules.foundation.events import EVENT_SCHEMAS, EventBus, EventError
from modules.foundation.tasks import (
    CANCELLED, COMPLETED, CREATED, FAILED, IllegalTransition, RUNNING, TASK_STATES, TASK_TRANSITIONS, TERMINAL_STATES, WAITING_FOR_APPROVAL, Task, TaskRunner,
)


# --- EVENT_SCHEMAS: الاتساق مع خطة الأساس -------------------------------------

def test_core_event_names_exist():
    required = {
        'conversation.started', 'conversation.updated', 'message.delta',
        'message.completed', 'voice.started', 'voice.transcribed',
        'voice.interrupted', 'screen.context.updated', 'task.created',
        'task.progress', 'task.needs_approval', 'task.completed', 'task.failed',
        'task.cancelled', 'memory.created', 'memory.updated', 'memory.deleted',
        'module.health_changed',
    }
    assert required <= set(EVENT_SCHEMAS)


def test_every_schema_has_at_least_one_required_field():
    for name, fields in EVENT_SCHEMAS.items():
        assert fields, f'{name} must declare required fields'


# --- EventBus ------------------------------------------------------------------

def test_publish_validates_unknown_names():
    bus = EventBus()
    with pytest.raises(EventError):
        bus.publish('totally.unknown', {'x': 1})


def test_publish_validates_required_fields():
    bus = EventBus()
    with pytest.raises(EventError, match='missing required fields'):
        bus.publish('message.delta', {'conversation_id': 'c1'})


def test_publish_delivers_to_subscribers():
    bus = EventBus()
    seen = []
    bus.subscribe('message.delta', lambda e: seen.append(e))
    event = bus.publish('message.delta', {'conversation_id': 'c1', 'message_id': 'm1', 'delta': 'hi'})
    assert seen == [event]
    assert event.payload['delta'] == 'hi'
    assert event.timestamp  # UTC ISO


def test_wildcard_subscription_receives_everything():
    bus = EventBus()
    names = []
    bus.subscribe('*', lambda e: names.append(e.name))
    bus.publish('voice.started', {'session_id': 's1'})
    bus.publish('task.created', {'task_id': 't1'})
    assert names == ['voice.started', 'task.created']


def test_unsubscribe_stops_delivery():
    bus = EventBus()
    seen = []
    unsub = bus.subscribe('task.created', lambda e: seen.append(e))
    bus.publish('task.created', {'task_id': 't1'})
    unsub()
    bus.publish('task.created', {'task_id': 't2'})
    assert len(seen) == 1


def test_failing_subscriber_does_not_break_others():
    bus = EventBus()
    seen = []

    def bad(event):
        raise RuntimeError('subscriber bug')

    bus.subscribe('task.created', bad)
    bus.subscribe('task.created', lambda e: seen.append(e.payload['task_id']))
    bus.publish('task.created', {'task_id': 't1'})
    assert seen == ['t1']


def test_history_is_bounded():
    bus = EventBus()
    for i in range(300):
        bus.publish('task.created', {'task_id': f't{i}'})
    assert len(bus.history()) == 200


def test_thread_safety_smoke():
    bus = EventBus()
    counter = {'n': 0}
    lock = threading.Lock()

    def on_event(event):
        with lock:
            counter['n'] += 1

    bus.subscribe('task.created', on_event)

    def worker():
        for i in range(50):
            bus.publish('task.created', {'task_id': f't{i}'})

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert counter['n'] == 200


# --- Task / TaskRunner -----------------------------------------------------------

def test_task_states_and_transitions_are_well_formed():
    assert set(TASK_STATES) == set(TASK_TRANSITIONS)
    for state, targets in TASK_TRANSITIONS.items():
        assert targets <= set(TASK_STATES)
        if state in TERMINAL_STATES:
            assert not targets, f'{state} must be terminal'


def test_happy_path_lifecycle():
    task = Task(goal='اجمع بيانات المشروع')
    runner = TaskRunner(task)
    runner.start_planning()
    runner.mark_ready(plan=['افتح المصدر', 'استخرج', 'لخص'])
    runner.start()
    runner.report_progress(0.5, 'نصف الطريق')
    runner.verify({'passed': True, 'checks': ['format', 'content']})
    assert task.state == COMPLETED
    assert task.progress == 1.0
    assert task.current_step == 3
    assert task.verification['passed'] is True
    assert task.is_terminal()


def test_illegal_transition_is_rejected():
    task = Task(goal='x')
    runner = TaskRunner(task)
    with pytest.raises(IllegalTransition):
        runner.transition(RUNNING)  # CREATED -> RUNNING غير مسموح
    assert task.state == CREATED


def test_unknown_state_rejected():
    with pytest.raises(IllegalTransition):
        TaskRunner(Task(goal='x')).transition('WARP')


def test_progress_bounds_enforced():
    runner = TaskRunner(Task(goal='x'))
    runner.start_planning()
    runner.mark_ready()
    runner.start()
    with pytest.raises(ValueError):
        runner.report_progress(1.5)


def test_approval_flow_resume_and_deny():
    task = Task(goal='حذف ملفات مؤقتة')
    runner = TaskRunner(task)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.request_approval('حذف 12 ملفًا في %TEMP%')
    assert task.state == WAITING_FOR_APPROVAL
    runner.resolve_approval(True, 'وافق المستخدم')
    assert task.state == RUNNING
    assert task.approval['decision'] == 'approved'


def test_approval_denial_cancels():
    task = Task(goal='x')
    runner = TaskRunner(task)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.request_approval('فعل خطير')
    runner.resolve_approval(False, 'رفض المستخدم')
    assert task.state == CANCELLED
    assert task.approval['decision'] == 'denied'


def test_verification_failure_fails_task():
    task = Task(goal='x')
    runner = TaskRunner(task)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.verify({'passed': False, 'error': 'المخرجات ناقصة'})
    assert task.state == FAILED
    assert 'المخرجات ناقصة' in task.errors


def test_task_events_flow_through_event_bus():
    bus = EventBus()
    seen = []
    bus.subscribe('*', lambda e: seen.append(e.name))
    task = Task(goal='x')
    runner = TaskRunner(task, event_bus=bus)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.report_progress(0.25)
    runner.verify({'passed': True})
    assert 'task.created' in seen
    assert 'task.progress' in seen
    assert 'task.completed' in seen
    assert task.events == ['task.created', 'task.progress', 'task.completed']


def test_failed_task_emits_error_payload():
    bus = EventBus()
    payloads = []
    bus.subscribe('task.failed', lambda e: payloads.append(e.payload))
    task = Task(goal='x')
    runner = TaskRunner(task, event_bus=bus)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.fail('انقطاع الشبكة')
    assert payloads and payloads[0]['error'] == 'انقطاع الشبكة'


def test_cancel_from_running():
    task = Task(goal='x')
    runner = TaskRunner(task)
    runner.start_planning(); runner.mark_ready(); runner.start()
    runner.cancel('طلب المستخدم')
    assert task.state == CANCELLED
    assert task.cancellation_requested is True


@pytest.mark.parametrize("stage", ("created", "planning", "ready"))
def test_task_can_be_cancelled_before_execution_and_cannot_resume(stage):
    bus = EventBus()
    cancelled_events = []
    bus.subscribe("task.cancelled", lambda event: cancelled_events.append(event.payload))
    task = Task(goal="مهمة في قائمة الانتظار")
    runner = TaskRunner(task, event_bus=bus)

    if stage in ("planning", "ready"):
        runner.start_planning()
    if stage == "ready":
        runner.mark_ready(plan=["خطوة لم تبدأ"])

    runner.cancel("إلغاء قبل التنفيذ")

    assert task.state == CANCELLED
    assert task.cancellation_requested is True
    assert len(cancelled_events) == 1
    assert cancelled_events[0]["task_id"] == task.id

    next_transition = {
        "created": runner.start_planning,
        "planning": runner.mark_ready,
        "ready": runner.start,
    }[stage]
    with pytest.raises(IllegalTransition):
        next_transition()


def test_event_payload_isolated_between_subscribers_and_return_value():
    bus = EventBus()
    seen = []

    def mutate(event):
        event.payload["task_id"] = "MUTATED"

    bus.subscribe("task.created", mutate)
    bus.subscribe("task.created", lambda event: seen.append(event.payload["task_id"]))
    returned = bus.publish("task.created", {"task_id": "original"})

    assert seen == ["original"]
    assert returned.payload["task_id"] == "original"
    assert bus.history()[0].payload["task_id"] == "original"


def test_event_history_returns_defensive_payload_copies():
    bus = EventBus()
    bus.publish("task.created", {"task_id": "original"})
    snapshot = bus.history()
    snapshot[0].payload["task_id"] = "mutated"
    assert bus.history()[0].payload["task_id"] == "original"


def test_event_bus_rejects_boolean_progress_and_non_dict_payloads():
    bus = EventBus()
    with pytest.raises(EventError):
        bus.publish("task.progress", {"task_id": "t1", "progress": True})
    with pytest.raises(EventError, match="payload must be a dict"):
        bus.publish("task.created", ["t1"])
    with pytest.raises(EventError, match="source must be a string"):
        bus.publish("task.created", {"task_id": "t1"}, source=123)


def test_subscriber_error_history_is_redacted_and_bounded():
    bus = EventBus()
    secret = "AIza" + "A" * 32

    def failing(_event):
        raise RuntimeError(f"provider error api_key={secret}")

    bus.subscribe("task.created", failing)
    for index in range(260):
        bus.publish("task.created", {"task_id": str(index)})

    assert len(bus.subscriber_errors) == 200
    assert secret not in repr(bus.subscriber_errors)
    assert "[redacted]" in repr(bus.subscriber_errors).lower()


def test_event_bus_rejects_non_finite_or_out_of_range_progress():
    bus = EventBus()
    for value in (float("nan"), float("inf"), -0.1, 1.1, 10**1000):
        with pytest.raises(EventError):
            bus.publish("task.progress", {"task_id": "t1", "progress": value})


def test_event_bus_rejects_non_callable_subscriber():
    bus = EventBus()
    with pytest.raises(EventError, match="callable"):
        bus.subscribe("task.created", "not a callback")


def test_subscriber_error_hook_receives_redacted_exception_and_isolated_event():
    from modules.foundation.events import EventBus

    received = []
    secret = "AIza" + "Q" * 32

    def bad(event):
        event.payload["task_id"] = "MUTATED"
        raise RuntimeError(f"provider failed api_key={secret}")

    bus = EventBus(
        on_subscriber_error=lambda name, event, exc: received.append(
            (event.payload["task_id"], str(exc))
        )
    )
    bus.subscribe("task.created", bad)
    bus.subscribe("task.created", lambda event: None)
    bus.publish("task.created", {"task_id": "original"})
    assert received[0][0] == "original"
    assert secret not in received[0][1]


def test_event_payload_secret_fields_are_redacted_before_delivery():
    from modules.foundation.events import EventBus

    secret = "ghp_" + "C" * 24
    seen = []
    bus = EventBus()
    bus.subscribe("task.failed", lambda event: seen.append(event.payload))
    returned = bus.publish(
        "task.failed",
        {
            "task_id": "t1",
            "error": f"request failed {secret}",
            "details": {"api_key": secret},
        },
    )
    assert secret not in repr(returned.payload)
    assert secret not in repr(seen)
    assert secret not in repr(bus.history())
    assert "[redacted]" in repr(returned.payload).lower()


def test_event_bus_rejects_oversized_payload_before_delivery():
    from modules.foundation.events import EventBus, EventError, _MAX_EVENT_PAYLOAD_BYTES

    bus = EventBus()
    with pytest.raises(EventError, match="size limit"):
        bus.publish(
            "task.failed",
            {"task_id": "t1", "error": "x" * (_MAX_EVENT_PAYLOAD_BYTES + 1)},
        )
