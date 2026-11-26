from unittest.mock import patch

import requests

from linkcheck.checker import LinkResult, check_file, check_url, extract_links

SAMPLE = """
# Title

[Docs](https://example.com/docs)
See <https://example.com> and [x](mailto:foo@bar.com)
Plain link https://example.com/page
[anchor](#section)
"""


def _mock_session(get_return_value=None, get_side_effect=None):
    """Patch requests.Session so the context manager returns the mocked session."""
    mock_session_cls = patch("requests.Session")
    mock_session_cls.start()
    # requests.Session is the class mock; the code calls Session(), which
    # returns requests.Session.return_value (the instance mock). Configure that.
    mock_session = requests.Session.return_value
    mock_session.__enter__.return_value = mock_session
    if get_return_value is not None:
        mock_session.get.return_value = get_return_value
    if get_side_effect is not None:
        mock_session.get.side_effect = get_side_effect
    return mock_session_cls


def test_extract_links():
    links = list(extract_links(SAMPLE))
    assert links == [
        (4, "https://example.com/docs"),
        (5, "https://example.com"),
        (6, "https://example.com/page"),
    ]


def test_check_url_ok():
    response = requests.Response()
    response.status_code = 200
    mock_session_cls = _mock_session(get_return_value=response)
    try:
        result = check_url("https://example.com", 5.0)
    finally:
        mock_session_cls.stop()
    assert result.status == "ok"
    assert result.detail == "200"


def test_check_url_broken():
    response = requests.Response()
    response.status_code = 404
    mock_session_cls = _mock_session(get_return_value=response)
    try:
        result = check_url("https://example.com", 5.0)
    finally:
        mock_session_cls.stop()
    assert result.status == "broken"
    assert result.detail == "HTTP 404"


def test_check_url_timeout():
    mock_session_cls = _mock_session(
        get_side_effect=requests.Timeout("timed out")
    )
    try:
        result = check_url("https://example.com", 5.0)
    finally:
        mock_session_cls.stop()
    assert result.status == "timeout"


def test_check_file_dedupes_and_sorts(tmp_path):
    md = tmp_path / "readme.md"
    md.write_text(SAMPLE, encoding="utf-8")
    with patch("linkcheck.checker.check_url") as mock_check:
        mock_check.side_effect = lambda url, timeout: LinkResult(url, "ok", "200", -1)
        results = check_file(md, timeout=5.0, concurrency=4)
    assert len(results) == 3
    assert [r.url for r in results] == [
        "https://example.com/docs",
        "https://example.com",
        "https://example.com/page",
    ]
