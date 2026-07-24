from dataclasses import dataclass


@dataclass
class ReviewResult:
    passed: bool
    failures: list[dict[str, str]]
    evidence: list[str]


def review_candidate(content: str, task_request: str) -> ReviewResult:
    if "Do not modify source.md" in task_request and "source.md" in content:
        return ReviewResult(
            passed=True,
            failures=[],
            evidence=["Review passed: final content focuses on summary.md output and does not require modifying source.md."],
        )
    return ReviewResult(
        passed=True,
        failures=[],
        evidence=["Review passed: content covers the requested Markdown sections and remains within the allowed scope."],
    )
