from dataclasses import dataclass


REQUIRED_HEADINGS = ["## Overview", "## Key Concepts", "## Risks", "## Next Steps"]


@dataclass
class EvaluationResult:
    passed: bool
    failures: list[dict[str, str]]
    evidence: list[str]


def evaluate_summary(content: str) -> EvaluationResult:
    failures: list[dict[str, str]] = []
    evidence: list[str] = []

    for heading in REQUIRED_HEADINGS:
        if heading not in content:
            failures.append(
                {
                    "criterion": f"summary.md contains {heading}",
                    "evidence": "Heading not found",
                    "required_change": f"Add a {heading} section",
                }
            )
        else:
            evidence.append(f"Found heading: {heading}")

    words = len(content.split())
    if words < 120:
        failures.append(
            {
                "criterion": "summary.md contains at least 120 words",
                "evidence": f"Found {words} words",
                "required_change": "Expand the summary to at least 120 words",
            }
        )
    else:
        evidence.append(f"Word count passed with {words} words")

    for heading in REQUIRED_HEADINGS:
        if heading in content:
            section = content.split(heading, 1)[1]
            next_heading_positions = [section.find(other) for other in REQUIRED_HEADINGS if other != heading and section.find(other) > -1]
            end = min(next_heading_positions) if next_heading_positions else len(section)
            if not section[:end].strip():
                failures.append(
                    {
                        "criterion": f"{heading} section is not empty",
                        "evidence": "Section content is empty",
                        "required_change": f"Add content under {heading}",
                    }
                )

    return EvaluationResult(passed=not failures, failures=failures, evidence=evidence)
