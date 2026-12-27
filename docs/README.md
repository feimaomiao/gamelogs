# Replay hosting proposal

This directory contains generated public-safe HTML, not raw game transcripts.
The viewer source and publisher live in [cedh-agents PR #51](https://github.com/caagendaz/cedh-agents/pull/51).

To activate with the future publisher, the repository owner can create a dedicated
gh-pages branch after reviewing and merging this PR, then select that branch and
/docs as the GitHub Pages publishing source. Only the static site directory
will be published; no change to the existing league sharing workflow is required.
Pages may also be served directly from main /docs for a manually maintained site.

The proposed URL for game 9001 is
https://feimaomiao.github.io/gamelogs/replays/game-9001/ once Pages is enabled and
if the repository uses its default Pages domain.

Use the independently generated public export, never the private replay. The
post-game replay is sampled at logged decision points; intervening actions are
not reconstructed. Card art is optional and loaded only when approved by a viewer.

The generated public payload was checked with the repository's disclosure patterns
before staging; the complete private replay is not included.
