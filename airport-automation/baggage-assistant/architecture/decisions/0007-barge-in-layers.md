# 0007. Barge-in in a noisy hall: layers plus a Stop button

Accepted, 2026-12-26. Contracts: [kiosk-session.asyncapi.yaml](../../contracts/websocket/kiosk-session.asyncapi.yaml) (`agent.stop`), [belt-agent.openapi.yaml](../../contracts/http/belt-agent.openapi.yaml) (`cancelTurn`).

**Context:** barge-in means the passenger interrupts the kiosk while it speaks. Pipecat interrupts on voice activity, after ~0.2 s of sound. At a belt, the kiosk's own voice, motors and crowd noise would cut answers off.

## Decision
Several layers filter out noise, and a Stop button always works.

| Layer | Mechanism (Pipecat 1.19.0) | Stops |
|---|---|---|
| 1 | WebRTC echo cancellation on the tablet (verify on device) | Kiosk interrupting itself |
| 2 | `RNNoiseFilter` before VAD | Belt motors, crowd |
| 3 | `MinWordsUserTurnStartStrategy`: 2 words while speaking, interim transcripts | Coughs, single stray words |
| 4 | Stop button → `agent.stop` → cancel turn, stop speech | Everything; deterministic |
| later | Krisp VIVA interruption prediction (commercial) or Deepgram Flux turn events, tested with recorded hall noise | Background talk vs real interruptions |

- A final is the passenger's whole turn. Silence ends it, not each speech-to-text segment.
- A final counts as a turn only with enough words:

  | State | Needed |
  |---|---|
  | Nothing runs | 1+ word at confidence ≥ `voice.min_confidence` |
  | Kiosk speaking, a turn running, or a scan open | 2+ words |

- Partial transcripts never count as activity.
- Stop after the final text was sent: speech stops and nothing more is sent. `interrupted` is sent only for a running turn.
- The `interrupted` text is approximate, because TTS timing is per sentence.
- A tool call already sent may still complete. Its result is discarded.
- **Rejected:** VAD only (false interruptions); push-to-talk only (unnatural and slower); no barge-in (the passenger can't correct a wrong answer).

## Consequences
- A PA announcement can pass layers 2–3 and barge in. This is a known limit ([known limits](../known-limits.md) 4).
- Scenarios V2, V3, V9, V10, V11 cover barge-in. Test with recorded belt-hall audio before tuning `min_words`.
