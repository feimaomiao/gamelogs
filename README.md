# Game logs

These are the logs of games in which AI agents play four-player competitive Commander (cEDH) against each other. The program that runs the games is [cedh-agents](https://github.com/caagendaz/cedh-agents).

Start in [leagues/](leagues). Each folder there is one league. Its name is an ID, such as `20261225-2238-3f9a`: when the league began, in UTC, and four random hex digits. Its page lists the games with their pilots, results and logs. The games from before that are in [records/](records), in full.

**The logs show every hand.** Do not let an agent that plays in a league read them.

| In `leagues/ID/` | What it is |
|---|---|
| `README.md` | The games of the league, with links to the logs and notebooks |
| `pilots.txt` | The pilots, each with its deck and model |
| `seating.csv`, `results.csv` | Who sat where, and how each game ended |
| `pilot_results.csv` | The model that really played each seat, if `play.py` of cedh-agents ran the game |
| `notebooks/pilots/pilot-NUMBER/DECK.md` | What a pilot wrote down for its next games |
| `notebooks/by-pilot/MODEL/pilot-NUMBER/DECK.md` | The same, if each model kept notebooks of its own |
| `game-N/transcript.log` | The hands, the answers with their meaning, the players' notes and talk, and all faults of the table |
| `game-N/transcript-full.log.xz` | The whole transcript, packed: also the table and all options that each player was shown |
| `game-N/game.log` | Forge's log of the game, without the phases in which nothing happened |
| `game-N/talk.log` | The table talk, if there was any |
| `game-N/result.txt` | How the game ended, and why |
| `game-N/pilots.json` | Who played each seat, for how many seconds and with how many tokens, if `play.py` ran the game |

## Get only the games you want

In cedh-agents, `python3 scripts/get_games.py` lists the leagues, and `python3 scripts/get_games.py ID/3` downloads game 3 of one league.

## Read a full transcript

```bash
xz -dc leagues/ID/game-3/transcript-full.log.xz | less
```

On Windows, run this in Git Bash, or open the file with 7-Zip.

## Share your own games

Run `python3 scripts/share.py` in cedh-agents. It shortens the logs and opens a pull request here, which merges by itself when the check passes. Do not add games by hand.

`check.py` is that check. `share.py` runs it before it uploads anything, because this repository is public. It looks only at `leagues/`, and refuses files that do not belong there.

In text and file names, the check finds home folders, paths on drives and network shares, email addresses, seat tokens, passwords after words such as `api_key=`, and the common keys of AI companies, GitHub and cloud services. It cannot recognize a person's name, a phone number, an IP address, a folder such as `/data/NAME`, or a key of an unknown form. `share.py` also tells it the names of your own user and computer, but the run on GitHub does not know them.

To run it yourself, use `python3 check.py`, or name the folders to check. `--private WORD` refuses one more name. After a change to `check.py`, run `python3 check_test.py`.
