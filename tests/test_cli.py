from deviceguard.cli import main


def run(tmp_path, *argv):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(f"general:\n  database: '{tmp_path / 'dg.db'}'\n  log_path: '{tmp_path / 'logs'}'\n")
    return main(["-c", str(cfg), *argv])


def test_whitelist_and_status(tmp_path, capsys):
    assert run(tmp_path, "whitelist", "add", "0x0951", "1666", "ABC", "--note", "test") == 0
    assert run(tmp_path, "whitelist", "list") == 0
    assert "VID 0951 PID 1666 serial ABC" in capsys.readouterr().out
    assert run(tmp_path, "whitelist", "remove", "99") == 1
    assert run(tmp_path, "status") == 0
    assert run(tmp_path, "events", "--last", "24h", "--severity", "high") == 0
    assert "Hodisa yo'q" in capsys.readouterr().out


def test_scan_unsupported_os_is_clean_error(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")
    assert run(tmp_path, "scan") == 1
    assert "faqat Windows va Linux" in capsys.readouterr().err
