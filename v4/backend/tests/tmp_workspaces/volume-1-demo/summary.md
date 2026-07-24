## Overview

An agent loop starts with a goal and a visible current state. The system decides on a bounded action, performs that action through a safe tool, and then observes the result instead of assuming success.

## Key Concepts

The evaluator compares concrete evidence with acceptance criteria. When a result fails, the exact findings are carried forward so the next attempt knows what to repair instead of retrying blindly.

## Risks

Without limits, an agent can waste time or repeat weak actions. Clear stop conditions, explicit failures, and objective checks reduce that risk and keep the loop understandable.

## Next Steps

Use deterministic tests where possible, collect evidence after every action, and pause for human approval when automated checks have passed but a final review is still required.
