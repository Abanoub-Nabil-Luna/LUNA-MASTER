"""Regression tests for the dependency-free Qt control inventory."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from audit_ui_controls import audit_source, build_report  # noqa: E402


def test_detects_connected_and_unconnected_candidates_without_importing_qt():
    source = '''
class Window:
    def build(self):
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        self.help_button = QToolButton(self)
        self.search = QLineEdit(self)
        self.search.returnPressed.connect(self.run_search)
'''
    rows = audit_source(source, "fixture.py")
    by_name = {row["symbol"]: row for row in rows}
    assert by_name["self.send_button"]["signal_status"] == "signal_connection_seen"
    assert by_name["self.send_button"]["label"] == "Send"
    assert by_name["self.help_button"]["signal_status"] == "review_connection_not_found"
    assert by_name["self.search"]["signal_status"] == "signal_connection_seen"


def test_detects_local_widget_signal_connection():
    rows = audit_source('''
def build():
    action = QAction("Open", parent)
    action.triggered.connect(open_file)
''')
    assert len(rows) == 1
    assert rows[0]["signal_status"] == "signal_connection_seen"


def test_ignores_non_interactive_widgets_and_other_connect_calls():
    rows = audit_source('''
def build():
    title = QLabel("Hello")
    button = QPushButton("Run")
    worker.finished.connect(on_finished)
''')
    assert [row["widget"] for row in rows] == ["QPushButton"]
    assert rows[0]["signal_status"] == "review_connection_not_found"


def test_report_is_json_ready_and_declares_static_analysis_limitations(tmp_path):
    (tmp_path / "main.py").write_text('''\nbutton = QPushButton("OK")\nbutton.clicked.connect(done)\n''', encoding="utf-8")
    report = build_report(tmp_path)
    assert report["schema_version"] == 1
    assert report["scanned_files"] == 1
    assert report["control_count"] == 1
    assert report["counts_by_signal_status"] == {"signal_connection_seen": 1}
    assert report["counts_by_accessibility"]["accessible_name:visible_label"] == 1
    assert report["counts_by_accessibility"]["help_text:not_explicit"] == 1
    assert report["parse_errors"] == []
    assert any("does not prove runtime behavior" in item for item in report["limitations"])


def test_local_variable_connections_do_not_leak_between_methods():
    rows = audit_source('''
class Window:
    def build_send(self):
        button = QPushButton("Send")
        button.clicked.connect(self.send)
    def build_help(self):
        button = QPushButton("Help")
''')
    assert [row["signal_status"] for row in rows] == [
        "signal_connection_seen", "review_connection_not_found"
    ]


def test_self_attribute_connection_can_be_wired_in_another_method_of_same_class():
    rows = audit_source('''
class Window:
    def build(self):
        self.save_button = QPushButton("Save")
    def connect(self):
        self.save_button.clicked.connect(self.save)
''')
    assert rows[0]["signal_status"] == "signal_connection_seen"


def test_inventories_extended_inputs_tabs_tables_and_dialog_actions():
    source = '''
class ProjectDialog:
    def build(self):
        self.description = QPlainTextEdit()
        self.pages = QTabWidget()
        self.table = QTableWidget()
        self.buttons = QDialogButtonBox()
        self.buttons.accepted.connect(self.accept)
        self.description.textChanged.connect(self.validate)
'''
    rows = audit_source(source, "project_dialog.py")
    by_name = {row["symbol"]: row for row in rows}
    assert by_name["self.description"]["widget"] == "QPlainTextEdit"
    assert by_name["self.pages"]["widget"] == "QTabWidget"
    assert by_name["self.table"]["widget"] == "QTableWidget"
    assert by_name["self.buttons"]["signal_status"] == "signal_connection_seen"


def test_collects_explicit_accessibility_and_keyboard_metadata():
    source = '''
def build():
    send = QPushButton("Send")
    send.setAccessibleName("Send message")
    send.setAccessibleDescription("Send the current message")
    send.setToolTip("Send")
    send.setShortcut("Ctrl+Return")
    send.setFocusPolicy(Qt.StrongFocus)
    send.clicked.connect(send_message)
'''
    row = audit_source(source)[0]
    assert row["accessibility"] == {
        "accessible_name": "explicit",
        "accessible_description": "explicit",
        "help_text": "explicit",
        "keyboard_shortcut": "explicit",
        "focus_policy": "explicit",
    }


def test_accessibility_metadata_is_scoped_to_the_correct_widget():
    rows = audit_source('''
def build():
    first = QPushButton("First")
    first.setAccessibleName("First action")
    second = QPushButton("Second")
    second.clicked.connect(run_second)
''')
    by_name = {row["symbol"]: row for row in rows}
    assert by_name["first"]["accessibility"]["accessible_name"] == "explicit"
    assert by_name["second"]["accessibility"]["accessible_name"] == "not_explicit"
    assert by_name["second"]["signal_status"] == "signal_connection_seen"


def test_inventory_scope_includes_shared_ui_kit_and_excludes_tests(tmp_path):
    (tmp_path / "main.py").write_text('button = QPushButton("Main")\\n', encoding="utf-8")
    (tmp_path / "lok_ui_kit.py").write_text('button = QToolButton()\\n', encoding="utf-8")
    (tmp_path / "modules" / "ui").mkdir(parents=True)
    (tmp_path / "modules" / "ui" / "page.py").write_text('field = QLineEdit()\\n', encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_page.py").write_text('button = QPushButton()\\n', encoding="utf-8")
    report = build_report(tmp_path)
    assert report["scanned_files"] == 3
    assert report["control_count"] == 3
    assert "lok_ui_kit.py" in report["scope"]



def test_static_accessibility_audit_distinguishes_visible_labels_from_review_candidates():
    rows = audit_source('''
def build():
    labelled = QPushButton("Save")
    icon_only = QToolButton()
    icon_only.setToolTip("Open settings")
''')
    by_name = {row["symbol"]: row for row in rows}
    assert by_name["labelled"]["accessibility"]["accessible_name"] == "visible_label"
    assert by_name["icon_only"]["accessibility"]["accessible_name"] == "help_text_fallback"
    assert by_name["icon_only"]["accessibility"]["help_text"] == "explicit"
