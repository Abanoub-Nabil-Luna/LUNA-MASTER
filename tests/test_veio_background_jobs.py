import threading
import time
from pathlib import Path

import pytest

from veio_background_jobs import AgentJobError, AgentJobRegistry, JobStore


def _wait_until_done(registry, owner, job_id, timeout=2_000):
    return registry.wait(owner, job_id, timeout)


def test_job_runs_in_background_and_exposes_progress_and_output():
    registry = AgentJobRegistry(max_workers=2)
    owner = "session-a"
    started = threading.Event()
    release = threading.Event()

    def runner(handle, cancel):
        handle.update_progress("1/2 running")
        handle.append("first line\n")
        started.set()
        release.wait(2)
        handle.append("second line\n")
        return "pytest finished"

    try:
        job_id = registry.start("pytest", "pytest tests/test_sample.py", owner, runner)
        assert started.wait(1)
        snapshot = registry.get(owner, job_id)
        assert snapshot["status"] == "running"
        assert snapshot["progress"] == "1/2 running"
        assert registry.read_output(owner, job_id)["stdout"] == "first line\n"
        release.set()
        finished = _wait_until_done(registry, owner, job_id)
        assert finished["status"] == "completed"
        first = registry.read_output(owner, job_id)
        second = registry.read_output(owner, job_id)
        assert first["stdout"] == "second line\n"
        assert first["result"] == "pytest finished"
        assert second["result"] == ""
    finally:
        release.set()
        registry.close(wait=True)


def test_job_records_are_fenced_to_the_exact_chat_session_owner():
    registry = AgentJobRegistry()
    gate = threading.Event()

    def runner(handle, cancel):
        gate.wait(2)
        return "done"

    job_id = registry.start("build", "Build", "session-a", runner)
    try:
        with pytest.raises(AgentJobError) as exc:
            registry.get("session-b", job_id)
        assert exc.value.code == "JOB_FOREIGN_OWNER"
        with pytest.raises(AgentJobError):
            registry.kill("session-b", job_id)
        assert registry.list("session-b") == []
        assert len(registry.list("session-a")) == 1
    finally:
        gate.set()
        registry.close(wait=True)


def test_per_owner_concurrency_limit_does_not_block_another_session():
    registry = AgentJobRegistry(max_workers=2, max_concurrent_per_owner=1)
    gates = [threading.Event(), threading.Event()]
    started = [threading.Event(), threading.Event()]

    def runner_for(index):
        def run(handle, cancel):
            started[index].set()
            gates[index].wait(2)
            return str(index)
        return run

    first = registry.start("work", "First", "session-a", runner_for(0))
    try:
        assert started[0].wait(2), "first job must be running before the limit check"
        with pytest.raises(AgentJobError) as exc:
            registry.start("work", "Second", "session-a", runner_for(1))
        assert exc.value.code == "JOB_LIMIT_REACHED"
        second = registry.start("work", "Other session", "session-b", runner_for(1))
        assert started[1].wait(2), "second session job must be running before shutdown"
        assert registry.get("session-b", second)["status"] == "running"
    finally:
        gates[0].set()
        gates[1].set()
        registry.close(wait=True)
    assert registry.wait("session-a", first)["status"] == "completed"
    assert registry.wait("session-b", second)["status"] == "completed"


def test_waiting_output_wakes_on_new_output_without_cancelling_job():
    registry = AgentJobRegistry()
    release = threading.Event()

    def runner(handle, cancel):
        release.wait(0.5)
        handle.append("finished output")
        return "done"

    job_id = registry.start("work", "Wait test", "session-a", runner)
    try:
        waited = registry.read_output("session-a", job_id, wait=True, timeout_ms=1_500)
        assert waited["stdout"] == "finished output"
        assert waited["job"]["status"] == "completed"
        assert waited["result"] == "done"
    finally:
        release.set()
        registry.close(wait=True)


def test_wait_timeout_returns_current_running_state_and_keeps_job_alive():
    registry = AgentJobRegistry()
    release = threading.Event()
    job_id = registry.start(
        "work", "Timeout test", "session-a",
        lambda handle, cancel: (release.wait(2), "done")[1],
    )
    try:
        started = time.monotonic()
        waited = registry.read_output("session-a", job_id, wait=True, timeout_ms=80)
        elapsed = time.monotonic() - started
        assert waited["timed_out"] is True
        assert waited["job"]["status"] == "running"
        assert elapsed < 0.8
        assert registry.get("session-a", job_id)["status"] == "running"
    finally:
        release.set()
        registry.close(wait=True)


def test_output_ring_is_bounded_and_reports_dropped_bytes():
    registry = AgentJobRegistry(retain_bytes=4_096)
    job_id = registry.start(
        "work", "Large output", "session-a",
        lambda handle, cancel: (handle.append("x" * 6_000), "done")[1],
    )
    try:
        assert registry.wait("session-a", job_id)["status"] == "completed"
        output = registry.read_output("session-a", job_id)
        assert len(output["stdout"].encode("utf-8")) <= 4_096
        assert output["dropped_bytes"] >= 1_000
        assert registry.get("session-a", job_id)["retained_bytes"] <= 4_096
    finally:
        registry.close(wait=True)


def test_read_at_is_non_consuming_and_does_not_move_model_cursor():
    registry = AgentJobRegistry()
    job_id = registry.start(
        "work", "Observer read", "session-a",
        lambda handle, cancel: (handle.append("visible"), "done")[1],
    )
    try:
        assert registry.wait("session-a", job_id)["status"] == "completed"
        observer = registry.read_at("session-a", job_id, 0)
        assert observer["stdout"] == "visible"
        model = registry.read_output("session-a", job_id)
        assert model["stdout"] == "visible"
        assert registry.read_output("session-a", job_id)["stdout"] == ""
    finally:
        registry.close(wait=True)


def test_kill_requests_cooperative_cancellation_and_settles_only_after_stop():
    registry = AgentJobRegistry()
    started = threading.Event()

    def runner(handle, cancel):
        started.set()
        cancel.wait(2)
        handle.append("producer stopped")
        return "late result"

    job_id = registry.start("work", "Cancelable", "session-a", runner)
    try:
        assert started.wait(1)
        requested = registry.kill("session-a", job_id, "user stopped it")
        assert requested["outcome"] == "cancellation-requested"
        assert requested["job"]["status"] == "stopping"
        terminal = registry.wait("session-a", job_id)
        assert terminal["status"] == "killed"
        assert "stopped" in registry.read_output("session-a", job_id)["stdout"]
    finally:
        registry.close(wait=True)


def test_queued_job_can_be_cancelled_before_producer_starts():
    registry = AgentJobRegistry(max_workers=1, max_concurrent_per_owner=2)
    first_started = threading.Event()
    release_first = threading.Event()
    second_started = threading.Event()

    def first_runner(handle, cancel):
        first_started.set()
        release_first.wait(2)
        return "first done"

    def second_runner(handle, cancel):
        second_started.set()
        return "second done"

    first = registry.start("work", "First", "session-a", first_runner)
    try:
        assert first_started.wait(1)
        second = registry.start("work", "Second", "session-a", second_runner)
        cancelled = registry.kill("session-a", second)
        assert cancelled["outcome"] == "cancelled-before-start"
        assert registry.get("session-a", second)["status"] == "killed"
        assert second_started.is_set() is False
    finally:
        release_first.set()
        registry.close(wait=True)
    assert registry.wait("session-a", first)["status"] == "completed"


def test_producer_failure_is_reported_without_leaking_exception_message():
    registry = AgentJobRegistry()
    job_id = registry.start(
        "work", "Failure", "session-a",
        lambda handle, cancel: (_ for _ in ()).throw(ValueError("private user data")),
    )
    try:
        job = registry.wait("session-a", job_id)
        assert job["status"] == "failed"
        assert job["error_type"] == "ValueError"
        assert "private user data" not in repr(job)
    finally:
        registry.close(wait=True)


def test_progress_is_bounded_and_cleared_on_settlement():
    registry = AgentJobRegistry()
    gate = threading.Event()

    def runner(handle, cancel):
        handle.update_progress("حالة " + "x" * 500)
        gate.wait(2)
        return "done"

    job_id = registry.start("work", "Progress", "session-a", runner)
    try:
        progress = registry.get("session-a", job_id)["progress"]
        assert len(progress) <= 160
        gate.set()
        job = registry.wait("session-a", job_id)
        assert job["status"] == "completed"
        assert job["progress"] == ""
    finally:
        gate.set()
        registry.close(wait=True)


def test_foreign_and_malformed_ids_fail_closed():
    registry = AgentJobRegistry()
    job_id = registry.start("work", "ID", "session-a", lambda handle, cancel: "ok")
    try:
        with pytest.raises(AgentJobError) as exc:
            registry.get("session-a", "not-a-job-id")
        assert exc.value.code == "JOB_ID_INVALID"
        with pytest.raises(AgentJobError) as owner_error:
            registry.get("", job_id)
        assert owner_error.value.code == "JOB_OWNER_REQUIRED"
    finally:
        registry.close(wait=True)


def test_registry_closes_and_rejects_new_jobs():
    registry = AgentJobRegistry()
    registry.close(wait=True)
    with pytest.raises(AgentJobError) as exc:
        registry.start("work", "Closed", "session-a", lambda handle, cancel: "ok")
    assert exc.value.code == "JOB_SERVICE_CLOSED"



def test_explicit_failed_outcome_keeps_result_and_terminal_detail():
    from veio_background_jobs import JobResult

    registry = AgentJobRegistry()
    job_id = registry.start(
        "pytest", "Test failure", "session-a",
        lambda handle, cancel: (
            handle.append("2 failed"),
            JobResult("pytest exited with code 1", status="failed",
                      detail="pytest exited with non-zero code 1."),
        )[1],
    )
    try:
        job = registry.wait("session-a", job_id)
        assert job["status"] == "failed"
        assert job["detail"] == "pytest exited with non-zero code 1."
        output = registry.read_output("session-a", job_id)
        assert output["stdout"] == "2 failed"
        assert output["result"] == "pytest exited with code 1"
    finally:
        registry.close(wait=True)


def test_main_registers_session_scoped_job_tools_and_background_pytest():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    bridges_src = Path(__file__).resolve().parent.parent.joinpath("modules", "ui", "bridges.py").read_text(encoding="utf-8")
    # معالجات الأوامر النصية مستخرجة إلى modules/services/commands.py (المرحلة الثالثة).
    commands_src = Path(__file__).resolve().parent.parent.joinpath("modules", "services", "commands.py").read_text(encoding="utf-8")
    agent_tools_src = Path(__file__).resolve().parent.parent.joinpath("modules", "services", "agent_tools.py").read_text(encoding="utf-8")
    compile(source, "main.py", "exec")
    assert "AGENT_JOBS = AgentJobRegistry(" in source
    assert "Tool('job_output'" in agent_tools_src
    assert "Tool('job_list'" in agent_tools_src
    assert "Tool('job_kill'" in agent_tools_src
    assert "job_owner = str(active_session().get('id', '') or '')" in agent_tools_src
    assert "AGENT_JOBS.subscribe(" in source
    assert "class _AgentJobCompletionBridge(QObject)" in bridges_src
    assert "def _on_settled(self, event)" in bridges_src
    assert 'CHAT_DATA.get("sessions", [])' in bridges_src
    start = agent_tools_src.index("    def run_project_tests(args):")
    end = agent_tools_src.index("\n    tools.extend([", start)
    body = agent_tools_src[start:end]
    assert "AGENT_JOBS.start(" in body
    assert "_make_pytest_job_runner(" in body
    runner_start = agent_tools_src.index("    def _make_pytest_job_runner(target):")
    runner_body = agent_tools_src[runner_start:start]
    assert "subprocess.Popen(" in runner_body
    assert "subprocess.run(" not in runner_body
    assert "JobResult(" in runner_body
    assert "process.stdout.read(4096)" in runner_body
    assert "AgentJobRegistry" in source
    assert "proactive.run_reminder_now(items[index]['id'])" in commands_src



def test_settlement_listeners_receive_only_safe_metadata_once():
    registry = AgentJobRegistry()
    received = []
    settled = threading.Event()

    def collect(event):
        received.append(event)
        settled.set()

    dispose = registry.subscribe(collect)
    registry.subscribe(lambda event: (_ for _ in ()).throw(RuntimeError("observer failure")))
    job_id = registry.start(
        "pytest", "private/path/test_file.py", "session-a",
        lambda handle, cancel: "PRIVATE_TEST_OUTPUT",
    )
    try:
        assert registry.wait("session-a", job_id)["status"] == "completed"
        assert settled.wait(1)
        assert len(received) == 1
        notice = received[0]
        assert notice == {
            "event": "job.settled",
            "job_id": job_id,
            "owner": "session-a",
            "kind": "pytest",
            "status": "completed",
        }
        assert "PRIVATE_TEST_OUTPUT" not in repr(notice)
        dispose()
        settled.clear()
        second = registry.start("pytest", "another", "session-a", lambda handle, cancel: "done")
        assert registry.wait("session-a", second)["status"] == "completed"
        assert not settled.wait(0.05)
        assert len(received) == 1
    finally:
        dispose()
        registry.close(wait=True)


def test_queued_cancellation_emits_one_settlement_notice():
    registry = AgentJobRegistry(max_workers=1, max_concurrent_per_owner=3)
    received = []
    registry.subscribe(received.append)
    release = threading.Event()
    started = threading.Event()

    def first_runner(handle, cancel):
        started.set()
        release.wait(2)
        return "first"

    first = registry.start("work", "first", "session-a", first_runner)
    try:
        assert started.wait(1)
        second = registry.start("work", "second", "session-a", lambda handle, cancel: "second")
        result = registry.kill("session-a", second)
        assert result["outcome"] == "cancelled-before-start"
        notices = [item for item in received if item["job_id"] == second]
        assert len(notices) == 1
        assert notices[0]["status"] == "killed"
    finally:
        release.set()
        registry.close(wait=True)
    assert registry.wait("session-a", first)["status"] == "completed"



def test_main_registers_session_owned_reminder_management_tools():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    compile(source, "main.py", "exec")
    agent_tools_src = Path(__file__).resolve().parent.parent.joinpath("modules", "services", "agent_tools.py").read_text(encoding="utf-8")
    for tool_name in (
        "list_reminders",
        "create_reminder",
        "create_recurring_reminder",
        "pause_reminder",
        "resume_reminder",
        "run_reminder_now",
        "cancel_reminder",
    ):
        assert f"Tool('{tool_name}'" in agent_tools_src
    assert "owner and owner != job_owner" in agent_tools_src
    assert "target_session_id=job_owner" in agent_tools_src
    assert "proactive.list_reminders(include_done=True)" in agent_tools_src
    assert "always_confirm=True" in agent_tools_src



def test_job_store_disables_persistence_for_redirected_database_paths(tmp_path):
    outside = tmp_path / "outside.sqlite3"
    outside.write_bytes(b"must not be opened")
    linked_database = tmp_path / "linked.sqlite3"
    try:
        linked_database.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    store = JobStore(linked_database)
    assert store.available is False

    normal_database = tmp_path / "safe.sqlite3"
    Path(f"{normal_database}-wal").symlink_to(outside)
    sidecar_store = JobStore(normal_database)
    assert sidecar_store.available is False
    assert outside.read_bytes() == b"must not be opened"
