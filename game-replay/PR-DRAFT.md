# Interactive cEDH replay (draft)

A log-driven four-pilot Commander replay, starting with Game 9001. This is an observed-state reconstruction, not a live game or rules simulator.

## Planned scope
- Parse timestamped snapshots into a reusable timeline.
- Four upright battlefields, hands on outer edges, central life totals.
- Hover/focus card inspection, playback, scrubbing, and step controls.
- Browser-synthesized voices for captured public table talk.
- Optional private post-game hand inspection in local-only exports.
- Self-contained HTML export, no server required.

## Review checklist
- [ ] Validate board reconstruction against Game 9001.
- [ ] Test controls, card inspection, and accessibility.
- [ ] Verify speech timing and captions.
- [ ] Verify public exports omit hidden hands and private reasoning.
- [ ] Document snapshot gaps and other limitations.

No raw private logs, credentials, or private generated data should be committed. Do not merge until reviewed.
