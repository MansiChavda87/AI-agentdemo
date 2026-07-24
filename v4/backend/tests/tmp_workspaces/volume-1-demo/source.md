# Agent Loop Notes

An agent loop starts with a goal and current state. The agent chooses an
action, uses a tool and observes the result. An evaluator compares evidence
with acceptance criteria. If the result fails, the failure is returned to the
next attempt. The loop needs a maximum iteration count and may stop for human
approval. Tests should be objective where possible. Model reviewers can help
with requirements and UX, but they should provide concrete findings.
