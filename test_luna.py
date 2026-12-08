import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

import luna_app


class LunaCoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_config_dir = luna_app.CONFIG_DIR
        self.original_config_file = luna_app.CONFIG_FILE
        self.original_db_file = luna_app.DB_FILE
        luna_app.CONFIG_DIR = Path(self.temp.name)
        luna_app.CONFIG_FILE = luna_app.CONFIG_DIR / "config.json"
        luna_app.DB_FILE = luna_app.CONFIG_DIR / "memory.db"
        luna_app.init_db()

    def tearDown(self):
        luna_app.CONFIG_DIR = self.original_config_dir
        luna_app.CONFIG_FILE = self.original_config_file
        luna_app.DB_FILE = self.original_db_file
        self.temp.cleanup()

    def test_memory_crud(self):
        luna_app.save_memory("language", "Arabic")
        row = luna_app.memory_rows()[0]
        luna_app.save_memory("language", "English", row[0])
        updated = luna_app.memory_rows()[0]
        self.assertEqual(updated[2], "English")
        luna_app.delete_memory(row[0])
        self.assertEqual(luna_app.memory_rows(), [])

    def test_password_blocking(self):
        for text in ("password=secret", "كلمة المرور: abc", "رمز المرور = 123"):
            with self.assertRaises(ValueError):
                luna_app.require_safe_text(text)

    def test_agent_tool_allowlist(self):
        names = {tool["function"]["name"] for tool in luna_app.AGENT_TOOLS}
        self.assertEqual(
            names,
            {"open_app", "search_web", "organize_downloads", "create_document", "type_text"},
        )

    def test_file_actions_never_overwrite(self):
        home = Path(self.temp.name)
        with patch.object(Path, "home", return_value=home):
            (home / "Documents").mkdir(exist_ok=True)
            luna_app.create_document("note.txt", "hello")
            with self.assertRaises(FileExistsError):
                luna_app.create_document("note.txt", "overwrite")
            with self.assertRaises(ValueError):
                luna_app.create_document("secret.txt", "password=secret")

    def test_theme_persistence_and_defaults(self):
        luna_app.save_config(luna_app.load_config())
        config = luna_app.load_config()
        self.assertEqual(config["theme"], "LUNA Frost")
        self.assertEqual(len(luna_app.THEMES), 6)
        self.assertFalse(config["proactive_enabled"])

    def test_frost_shell_pages_are_real_widgets(self):
        app = QApplication.instance() or QApplication([])
        luna_app.TEST_MODE = True
        window = luna_app.LunaWindow(app)
        window.resize(1280, 720)
        window.show()
        app.processEvents()
        self.assertGreaterEqual(window.tabs.count(), 4)
        self.assertIsInstance(window.tabs.widget(0), luna_app.HomePage)
        self.assertIsInstance(window.tabs.widget(1), luna_app.WorkspacePage)
        self.assertIsInstance(window.tabs.widget(2), luna_app.QWidget)
        self.assertIsInstance(window.tabs.widget(3), luna_app.MemoryPanel)
        window.close()


if __name__ == "__main__":
    unittest.main()
