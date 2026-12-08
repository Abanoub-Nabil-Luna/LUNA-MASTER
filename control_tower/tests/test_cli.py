from luna_control_tower.cli import main


def test_cli_initializes_database(tmp_path, capsys):
    db_path = tmp_path / "cli.sqlite3"
    assert main(["--db", str(db_path), "init"]) == 0
    assert db_path.exists()
    output = capsys.readouterr().out
    assert "Database ready" in output
