from unittest.mock import patch

from linkcheck.checker import LinkResult
from linkcheck.cli import main


SAMPLE = "[a](https://example.com) and https://example.com/page\n"


def test_main_broken_exit_code(tmp_path):
    md = tmp_path / "readme.md"
    md.write_text(SAMPLE, encoding="utf-8")
    with patch("linkcheck.cli.check_file") as mock_check:
        mock_check.return_value = [
            LinkResult("https://example.com", "broken", "HTTP 404", 1),
            LinkResult("https://example.com/page", "ok", "200", 1),
        ]
        assert main([str(md)]) == 1


def test_main_ok_exit_code(tmp_path):
    md = tmp_path / "readme.md"
    md.write_text(SAMPLE, encoding="utf-8")
    with patch("linkcheck.cli.check_file") as mock_check:
        mock_check.return_value = [
            LinkResult("https://example.com", "ok", "200", 1),
            LinkResult("https://example.com/page", "ok", "200", 1),
        ]
        assert main([str(md)]) == 0


def test_main_missing_path(tmp_path):
    assert main([str(tmp_path / "does-not-exist.md")]) == 2


def test_main_empty_dir(tmp_path):
    assert main([str(tmp_path)]) == 0
