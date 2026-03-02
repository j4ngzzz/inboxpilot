import re
from typing import TypedDict

import aiospamc


class SpamRule(TypedDict):
    score: float
    rule: str
    description: str


class SpamResult(TypedDict):
    score: float
    threshold: float
    is_spam: bool
    rules: list[SpamRule]


async def check_spam_score(
    email_content: bytes,
    host: str = "spamassassin",
    port: int = 783,
) -> SpamResult:
    response = await aiospamc.check(email_content, host=host, port=port)
    score: float = response.headers.spam.score
    threshold: float = response.headers.spam.threshold

    report_response = await aiospamc.report(email_content, host=host, port=port)
    rules = parse_rules(report_response.body.decode())

    return SpamResult(
        score=score,
        threshold=threshold,
        is_spam=score >= threshold,
        rules=rules,
    )


def parse_rules(report_text: str) -> list[SpamRule]:
    rules: list[SpamRule] = []
    for line in report_text.split("\n"):
        match = re.match(r"\s*(-?\d+\.?\d*)\s+(\S+)\s+(.*)", line)
        if match:
            rules.append(
                SpamRule(
                    score=float(match.group(1)),
                    rule=match.group(2),
                    description=match.group(3).strip(),
                )
            )
    return rules
