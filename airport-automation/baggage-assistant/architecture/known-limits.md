# Known limits

What the design doesn't solve, and why that's accepted.

| # | Limit | Why it's accepted | What would improve it |
|---|---|---|---|
| 1 | **Masking can miss things.** Patterns won't catch every name or every number in an unusual format. | Masking is one layer. The real protection is that the systems never return personal data to the agent. | A model that detects personal data, and more test cases from real conversations. |
| 2 | **The reply kind comes from the LLM, so it can be wrong.** | It only affects what's shown and counted, never what the agent may access. Scopes and the scan decide that. | A better LLM, and an evaluation set of labelled replies. |
| 3 | **The next passenger can continue the last session**, including its verified bags, if they arrive within 35 s, before the goodbye. Bystander speech can keep a session alive. An open scan stretches the window to 135 s, plus up to 30 s for the reply to the expiry. | The window is short, and the session ends by itself. | Presence detection, such as a camera. Out of scope. |
| 4 | **A PA announcement can interrupt the kiosk.** Clear speech passes the noise filter, the 2-word rule and the confidence check, so it can barge in. | The answer stays on screen, the passenger can ask again, and Stop and typing still work. | Interruption prediction tested with recorded hall noise (ADR 0007, later layer). |
