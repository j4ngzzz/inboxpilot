from unittest.mock import AsyncMock, patch

from app.services.spam_scorer import check_spam_score, parse_rules

SAMPLE_REPORT = """\
Content analysis details:   (5.6 points, 5.0 required)

 pts rule name              description
---- ---------------------- --------------------------------------------------
 0.9 SPF_FAIL               SPF: sender does not match SPF record (fail)
-0.1 DKIM_VALID_AU          DKIM: message has a valid signature
 3.5 BAYES_99               BODY: Bayes spam probability is 99 to 100%
 0.1 MIME_HTML_ONLY         Message only has text/html MIME parts
 1.2 RCVD_IN_SBL            Listed in Spamhaus SBL"""


class _SpamHeader:
    def __init__(self, score: float, threshold: float) -> None:
        self.score = score
        self.threshold = threshold


class _CheckHeaders:
    def __init__(self, score: float, threshold: float) -> None:
        self.spam = _SpamHeader(score, threshold)


class _CheckResponse:
    def __init__(self, score: float, threshold: float) -> None:
        self.headers = _CheckHeaders(score, threshold)


class _ReportResponse:
    def __init__(self, body: bytes) -> None:
        self.body = body


async def test_check_spam_score_is_spam() -> None:
    mock_check = AsyncMock(return_value=_CheckResponse(score=5.6, threshold=5.0))
    mock_report = AsyncMock(return_value=_ReportResponse(body=SAMPLE_REPORT.encode()))

    with patch("aiospamc.check", mock_check), patch("aiospamc.report", mock_report):
        result = await check_spam_score(b"From: sender@example.com\r\nSubject: Test\r\n\r\ntest")

    assert result["score"] == 5.6
    assert result["threshold"] == 5.0
    assert result["is_spam"] is True
    assert len(result["rules"]) == 5


async def test_check_spam_score_not_spam() -> None:
    mock_check = AsyncMock(return_value=_CheckResponse(score=1.5, threshold=5.0))
    mock_report = AsyncMock(return_value=_ReportResponse(body=b""))

    with patch("aiospamc.check", mock_check), patch("aiospamc.report", mock_report):
        result = await check_spam_score(b"From: sender@example.com\r\nSubject: Test\r\n\r\nHello")

    assert result["score"] == 1.5
    assert result["threshold"] == 5.0
    assert result["is_spam"] is False
    assert result["rules"] == []


async def test_check_spam_score_at_threshold() -> None:
    """Score exactly equal to threshold is treated as spam."""
    mock_check = AsyncMock(return_value=_CheckResponse(score=5.0, threshold=5.0))
    mock_report = AsyncMock(return_value=_ReportResponse(body=b""))

    with patch("aiospamc.check", mock_check), patch("aiospamc.report", mock_report):
        result = await check_spam_score(b"email content")

    assert result["is_spam"] is True


async def test_check_spam_score_custom_host_port() -> None:
    mock_check = AsyncMock(return_value=_CheckResponse(score=2.0, threshold=5.0))
    mock_report = AsyncMock(return_value=_ReportResponse(body=b""))

    with patch("aiospamc.check", mock_check), patch("aiospamc.report", mock_report):
        result = await check_spam_score(b"email", host="localhost", port=7835)

    mock_check.assert_called_once_with(b"email", host="localhost", port=7835)
    mock_report.assert_called_once_with(b"email", host="localhost", port=7835)
    assert result["score"] == 2.0


def test_parse_rules_extracts_all_rules() -> None:
    rules = parse_rules(SAMPLE_REPORT)
    assert len(rules) == 5


def test_parse_rules_spf_fail() -> None:
    rules = parse_rules(SAMPLE_REPORT)
    spf = next(r for r in rules if r["rule"] == "SPF_FAIL")
    assert spf["score"] == 0.9
    assert "SPF" in spf["description"]


def test_parse_rules_negative_score() -> None:
    rules = parse_rules(SAMPLE_REPORT)
    dkim = next(r for r in rules if r["rule"] == "DKIM_VALID_AU")
    assert dkim["score"] == -0.1


def test_parse_rules_bayes() -> None:
    rules = parse_rules(SAMPLE_REPORT)
    bayes = next(r for r in rules if r["rule"] == "BAYES_99")
    assert bayes["score"] == 3.5
    assert "99" in bayes["description"]


def test_parse_rules_empty_input() -> None:
    assert parse_rules("") == []


def test_parse_rules_no_matching_lines() -> None:
    assert parse_rules("Content analysis details:\n\n pts rule name\n") == []
