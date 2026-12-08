import tempfile
import unittest
import gc
import subprocess
from pathlib import Path

from control_tower.database import Database
from control_tower.services import ControlTowerService, contains_secret
from control_tower.git_foundation import GitFoundation


class ControlTowerCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "tower.db")
        self.db.initialize()
        self.service = ControlTowerService(self.db)

    def tearDown(self):
        gc.collect()
        for db_path in (Path(self.temp.name) / "tower.db", Path(self.temp.name) / "backup.db"):
            if db_path.exists():
                try:
                    import sqlite3
                    conn = sqlite3.connect(str(db_path))
                    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                    conn.close()
                except Exception:
                    pass
        try:
            self.temp.cleanup()
        except PermissionError:
            pass

    def test_project_and_task_lifecycle(self):
        project_id = self.service.create_project("Control Tower", "Internal management")
        task_id = self.service.create_task(project_id, "Build UI", "PySide6 desktop UI")
        self.service.transition_task(task_id, "READY")
        self.service.transition_task(task_id, "IN_PROGRESS")
        with self.assertRaises(ValueError):
            self.service.transition_task(task_id, "DONE")
        self.service.transition_task(task_id, "IN_REVIEW")
        self.service.transition_task(task_id, "DONE")
        tasks = self.service.list_tasks(project_id)
        self.assertEqual(tasks[0]["state"], "DONE")

    def test_provider_cannot_enable_unverified(self):
        provider_id = self.service.register_provider("Gemini", "Browser assistant", "https://gemini.google.com")
        with self.assertRaises(ValueError):
            self.service.set_provider_enabled(provider_id, True)

    def test_handoff_blocks_confidential_and_secret(self):
        provider_id = self.service.register_provider("ChatGPT", "Browser", "https://chatgpt.com")
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE providers SET eligible=1,enabled=1,state='AVAILABLE' WHERE id=?",
                (provider_id,),
            )
        for data_class in ("CONFIDENTIAL", "SECRET"):
            with self.assertRaises(ValueError):
                self.service.create_handoff(None, provider_id, "Review", "ANALYSIS", data_class, "Analyze the brief.")

    def test_handoff_secret_detection(self):
        provider_id = self.service.register_provider("ChatGPT", "Browser", "https://chatgpt.com")
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE providers SET eligible=1,enabled=1,state='AVAILABLE' WHERE id=?",
                (provider_id,),
            )
        with self.assertRaises(ValueError):
            self.service.create_handoff(None, provider_id, "Review", "ANALYSIS", "PUBLIC",
                                        "api_key=sample-secret")
        self.assertTrue(contains_secret("github_token=ghp_abcdefghijklmnopqrstuv"))

    def test_handoff_and_response_recording(self):
        provider_id = self.service.register_provider("ChatGPT", "Browser", "https://chatgpt.com")
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE providers SET eligible=1,enabled=1,state='AVAILABLE' WHERE id=?",
                (provider_id,),
            )
        handoff_id = self.service.create_handoff(
            None, provider_id, "Review architecture", "CODE_REVIEW", "PUBLIC",
            "Review the architecture and provide findings.",
        )
        self.service.save_handoff_response(handoff_id, "Approved with minor changes.")
        with self.db.connect() as conn:
            row = conn.execute("SELECT status,response FROM handoffs WHERE id=?", (handoff_id,)).fetchone()
        self.assertEqual(row["status"], "RESPONSE_CAPTURED")
        self.assertEqual(row["response"], "Approved with minor changes.")

    def test_database_integrity_and_backup(self):
        project_id = self.service.create_project("Backup Test", "")
        self.assertEqual(self.db.integrity_check(), "ok")
        backup = self.db.backup(Path(self.temp.name) / "backup.db")
        self.assertTrue(backup.exists())
        backup_db = Database(backup)
        self.assertEqual(backup_db.integrity_check(), "ok")

    def test_dashboard_counts_real_records(self):
        project_id = self.service.create_project("Dashboard", "")
        task_id = self.service.create_task(project_id, "Task", "")
        dashboard = self.service.dashboard()
        self.assertEqual(dashboard["projects"], 1)
        self.assertEqual(dashboard["active_tasks"], 1)


if __name__ == "__main__":
    unittest.main()
