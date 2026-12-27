# Guardrails

Rules that prevent costly or irreversible mistakes. Read them before writing code.

| File | Use |
|---|---|
| `system-rules.md` | R1–R17: never break them; each has a test |
| `frozen-decisions.md` | Names and boundaries that change only with a new version and a decision record |
| `review-triggers.md` | Changes that need the architect's review; CODEOWNERS |
| `components/*.md` | Per component: must, must not, done when |
| `languages/*.md` | Per language: do and don't |

Order of authority:

1. System rules
2. Decision records (`architecture/decisions/`)
3. Contracts
4. Component guardrails

A conflict between them is a bug. Raise it; don't pick one.
