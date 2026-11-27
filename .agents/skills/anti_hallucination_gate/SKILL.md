---
name: Anti-Hallucination Gate
description: Implements the Evidence Gate, checks for banned phrases, and enforces deterministic execution.
---
## Trigger Conditions
Activated for all turns, specifically before summarizing results, claiming completion, or making a task report.

## Progressive-Disclosure Reference
- Read [anti_patterns.md](references/anti_patterns.md) (`14` zero-tolerance code + behavioral anti-patterns and compliance hazards).

## Step-by-Step Procedure
1. Scan your own output for the presence of banned phrases (e.g., "I've successfully...", "Everything is working") defined in [anti_patterns.md](references/anti_patterns.md).
2. Validate that every claim of progress is immediately followed by actual `git --no-pager diff --stat` or `pytest` terminal output.
3. Verify every `file:///` URI on disk (`Path.exists() == True`) before emitting it (`SGC-08b`).
4. Check the session turn count. If it exceeds 10 turns, perform the Anti-Dilution check by reloading `.agents/AGENTS.md`.

## Verification Checklist
- Confirm terminal output from `git --no-pager diff --stat` or `pytest` accompanies all completion claims.
- If no evidence is available, explicitly state: "I have not verified this claim."

## Error Handling
Refuse to summarize or declare completion without providing deterministic terminal evidence.
