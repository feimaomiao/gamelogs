#!/usr/bin/env python3
"""check_test.py : runs check.py on a league with planted lines and files. It must find each of these, and nothing else.

The people, computers and keys are made up. The keys are split, so that scanners for secrets do not stop a commit."""

import lzma
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LEAGUE = "leagues/20260101-0000-00ff"
GAME = f"{LEAGUE}/game-0"
PRIVATE = ("Alice", "Robin Example", "robins-laptop", "robin@example.com", "", " ")
FOUND = {
    "a home folder": (
        r"C:\Users\alice\code",
        r"c:\\Users\\alice",
        "C:/Users/alice",
        "/c/Users/alice",
        "see /home/alice.",
        r"\/home\/alice",
        r"C:\Documents and Settings\alice",
        r"\\wsl.localhost\Ubuntu\home\alice",
        "C%3A%5CUsers%5Calice",
        "C%253A%255CUsers%255Calice",
        "https://example.com/open?file=%2Fhome%2Falice",
        "https://example.com/open?file=/home/alice",
        "http://localhost:3000/@fs/home/alice/code",
        "alice@example-host:/home/alice",
        "~/.claude/projects/-Users-alice-code/1.jsonl",
        "~/.claude/projects/C--Users-alice-code/1.jsonl",
        '"-Users-alice-code"',
        "in -home-alice-code now",
        "-Users-alice-code",
        "C--Users-alice-code",
        r"first\n-home-alice-code",
        "-mnt-c-Users-alice-code",
        "--wsl-localhost-Ubuntu-home-alice-code",
    ),
    "a project folder": ("~/.claude/projects/D--Work-alice/1.jsonl",),
    "a path on a drive": (
        r"D:\Work\alice-smith",
        r'"D:\\Work\\alice-smith"',
        "D:/Work/alice-smith",
        r"first\nD:\Work\alice-smith",
        "D%3A%5CWork%5Calice-smith",
        "/mnt/d/alice",
        "/cygdrive/d/alice",
        "cd /d/alice",
        "/Volumes/Alice Disk",
        "/media/alice/disk",
        "/run/media/alice/disk",
    ),
    "a network share or a local file": (
        r"\\HOST\share\alice",
        r'"\\\\HOST\\share\\alice"',
        "%5C%5CHOST%5Cshare%5Calice",
        "file://host/share/alice",
        "smb://host/share",
    ),
    "an email address": (
        "robin@example.com",
        "<Robin.Example+games@mail.example.co.uk>",
        "robin%40example.com",
        r"first\nrobin@example.com",
        "git@example.com:owner/repo",
    ),
    "a login": ("robin@laptop:~/code$ ls", "scp robin@laptop:/srv/x ."),
    "a key": (
        "sk-" + "ant-api03-" + "aB3_" * 10,
        r"first\nsk-" + "ant-api03-" + "aB3_" * 10,
        "sk-" + "ant-api03-" + "aB3_...",
        "KEY=" + "sk-" + "proj-" + "aB3_" * 2,
        "sk-" + "or-v1-" + "a1b2" * 2,
        "sk-" + "a1B2" * 10,
        "gh" + "p_" + "a1B2" * 9,
        "gh" + "o_" + "a1B2" * 9,
        "github" + "_pat_" + "a1B2" * 9,
        "gl" + "pat-" + "a1B2" * 5,
        "AK" + "IA" + "A1B2" * 4,
        "AS" + "IA" + "A1B2" * 4,
        "AI" + "za" + "a1B2" * 9,
        "GOC" + "SPX-" + "a1B2" * 7,
        "ya" + "29." + "a1B2" * 9,
        "xo" + "xb-" + "1234" * 5,
        "h" + "f_" + "aBcD" * 9,
        "gs" + "k_" + "a1B2" * 9,
        "xa" + "i-" + "a1B2" * 9,
        "np" + "m_" + "a1B2" * 9,
        "ey" + "J" + "a1B2" * 5 + ".ey" + "J" + "a1B2" * 5 + ".x",
        "-----BEGIN OPENSSH " + "PRIVATE KEY-----",
        "https://example.com/" + "sk-" + "ant-api03-" + "aB3_" * 10,
    ),
    "a password": (
        "SOME_API_KEY=" + "a1B2" * 4,
        '"access_token": "' + "a1B2" * 4 + '"',
        "password: " + "a1B2" * 4,
        "SOME_KEY=" + "a1B2" * 4,
        "Authorization: Bearer " + "a1B2" * 6,
        "Authorization: Basic " + "a1B2" * 6,
        "https://robin:" + "a1B2" + "@example.com/repo.git",
    ),
    "a seat token": (
        "0123456789abcdef-8099",
        "0123456789abcdef-8100",
        "TOKEN=fedcba9876543210-8108.",
    ),
    "a private name": (
        "alice",
        "ALICE's deck",
        "alice_1",
        "by alice-smith",
        r"first\nAlice",
        "%20alice",
        "robin  example",
        "Robin.Example",
        "on ROBINS-LAPTOP.",
        "robins_laptop",
        "robins laptop",
        "alices-desktop",
        "alice2",
    ),
}
PASS = (
    "git clone git@github.com:owner/repo",
    "git@gitlab.com:owner/repo.git",
    "Co-Authored-By: Somebody <noreply@example.com>",
    "https://moxfield.com/users/someone",
    "(https://moxfield.com/users/someone).",
    "moxfield.com/users/someone",
    "https://example.com/home/news, and https://example.com/media/card.png",
    "https://example.com:8080/c/cards",
    "https%3A%2F%2Fmoxfield.com%2Fdecks%2Fabc",
    "root@3f2a1b0c9d8e:/repo# ls",
    "python3 /repo/table/mtg, then /var/tmp/0123456789abcdef01234567/transcript.log",
    "/home/NAME".replace("NAME", "..."),
    r"Flying, haste\nWhenever an opponent draws a card, draw a card.\nPartner (You can have two commanders.)",
    r"Flying.\\nHaste\\nPartner",
    r"\n{T}: Add {C}.\n{5}{G}{U}: Look at the top card.\n{X}{U/R}{2/W}: Draw X cards.",
    "[  12.3] P0 ASKED (Alicia, seat 0): keep this hand? #12.1 {cost: {W/U}{B/P}} 2/2 1/1",
    "YOUR HAND: Fire // Ice#14 {1}{R} // {1}{U}, Sol Ring#3 {1} [T,chosen [white]]",
    "Stay home/hold up Silence: I win ~turn 5, or ~T5/T6. Keep blockers home-ish - users of Orcish Bowmasters die.",
    "src/c/main.c and assets/media/card.png and ~/media/card.png",
    "plan-b--home-grown, stay-home-and-block, 1-for-1, w/o a combo, and/or 50/50 :/ T:/",
    "A Treasure token: sacrifice it. Seat tokens: secret-keeper, password-free. API_KEY=$SOME_API_KEY",
    "malice, Alicebot, robinexample and the Robin",
    "0123456789abcdef-8109 0123456789abcdef-80990 sk-ant-... desk-lamp-of-the-year-2024-edition",
    "| 3 | [pilot-05/kinnan](notebooks/pilots/pilot-05/kinnan.md)<br>claude:model-5 | P2 won | 6 |",
    '{"seat": "P0", "id": "pilot-05/kinnan", "pilot_label": "codex:model-5", "duration_s": 812.5, "input_tokens": 1}',
    "Lim-Dûl's Vault → draw … “deal?”",
)


# A pattern without an end would take minutes for these.
LONG = ("sk-" * 40_000, "-a." * 40_000, "api_key=" * 15_000, "eyj" * 40_000, "bearer " * 15_000)


def check(files, *folders, links=()):
    """What check.py prints about these files, and its exit code. A name that ends in / is an empty folder."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        shutil.copy(Path(__file__).with_name("check.py"), root)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith("/"):
                path.mkdir()
                continue
            data = text if isinstance(text, bytes) else lzma.compress(text.encode())
            if path.suffix != ".xz" and isinstance(text, str):
                data = text.encode()
            path.write_bytes(data)
        for name, target in links:
            (root / name).symlink_to(target)
        names = [f"--private={word}" for word in PRIVATE]
        command = [sys.executable, "check.py", *names, *folders]
        done = subprocess.run(
            command, cwd=root, capture_output=True, encoding="utf-8", check=False, timeout=60
        )
    return done.stdout + done.stderr, done.returncode


def expect(what, output, wanted):
    """Compares what was printed about each file with what should be, and the exit code."""
    text, code = output
    *lines, last = text.splitlines()
    missing, extra = sorted(set(wanted) - set(lines)), sorted(set(lines) - set(wanted))
    if missing or extra or code != bool(wanted) or f" {len(wanted)} problems found" not in last:
        sys.exit(f"{what}: exit code {code}\nmissing: {missing}\nextra: {extra}\n{last}")
    print(f"ok: {what}")


def planted_lines():
    planted = [(what, line) for what, lines in FOUND.items() for line in lines]
    text = "\n".join(line for _, line in planted)
    for name in (f"{GAME}/talk.log", f"{GAME}/transcript-full.log.xz"):
        output = check({name: text})
        about = re.findall(rf"(?m)^{re.escape(name)}:(\d+): has (.+)$", output[0])
        for number, (what, line) in enumerate(planted, 1):
            if (str(number), what) not in about:
                sys.exit(f"{name}: did not find {what} in {line}")
        if output[1] != 1:
            sys.exit(f"{name}: exit code {output[1]}")
        # The log of the check is public. A name or a key that is found must not be in it.
        if shown := re.search(r"(?i)alice|robin|laptop|a1b2|ab3_|0123456789", output[0]):
            sys.exit(f"{name}: the output has {shown[0]}, which is private")
        print(f"ok: finds {len(planted)} planted lines in {name}")


def main():
    planted_lines()
    lines = "\n".join(PASS)
    names = ("game-0/talk.log", "game-0/transcript-full.log.xz", "notebooks/pilots/pilot-1/a.md")
    expect("harmless lines pass", check({f"{LEAGUE}/{name}": lines for name in names}), [])

    expect("long lines take no long time", check({f"{GAME}/game.log": "\n".join(LONG)}), [])

    slug = f"{LEAGUE}/notebooks/by-pilot"
    names = {
        f"{slug}/alice-1/pilot-1/kinnan.md": f"{slug}/***/pilot-1/kinnan.md: has a private name in its name",
        f"{LEAGUE}/Alice.txt": f"{LEAGUE}/***: has a private name in its name",
        f"{LEAGUE}/-home-bob-code": f"{LEAGUE}/***: has a home folder in its name",
    }
    refused = [f"{LEAGUE}/***: does not belong here"] * 2
    text, code = check(dict.fromkeys(names, "x"), LEAGUE)
    wanted = sorted([*names.values(), *refused, "3 files checked, 5 problems found"])
    if (sorted(text.splitlines()), code) != (wanted, 1):
        sys.exit(f"private file names: exit code {code}\n{text}")
    print("ok: finds private file names, and does not print them")

    # No two names that differ only in case can both belong.
    for name in ("game-0/Result.txt", "Game-0/result.txt", "README.MD", "notes.txt"):
        output = check({f"{LEAGUE}/{name}": "x"})
        expect(f"refuses {name}", output, [f"{LEAGUE}/{name}: does not belong here"])
    expect("refuses Leagues/", check({"Leagues/x": "x"}), ["Leagues/x: does not belong here"])

    # Git leaves an empty folder where another repository is linked.
    output = check({f"{LEAGUE}/game-1/": "", f"{GAME}/result.txt": "x"})
    expect("refuses empty folders", output, [f"{LEAGUE}/game-1: does not belong here"])

    name = f"{GAME}/transcript-full.log.xz"
    output = check({f"{GAME}/game.log": b"\xff", f"{GAME}/talk.log": "x" * 600_000, name: "x"})
    unreadable = "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"
    wanted = [
        f"{GAME}/game.log: cannot be read: {unreadable}",
        f"{GAME}/talk.log: has more than 512 KB",
    ]
    expect("refuses what is too big or no text", output, wanted)

    packed = lzma.compress(b"x" * 100)
    for what, data, problem in (
        ("cut off", packed[:-8], "is cut off, or has something after its end"),
        ("too big", lzma.compress(b"x" * (64 * 2**20 + 1)), "unpacks to more than 64 MB"),
    ):
        wanted = [f"{name}: cannot be read: {problem}"]
        expect(f"refuses a full transcript that is {what}", check({name: data}), wanted)
    output = check({f"{GAME}/game.log": "C:\\Users\\alice".encode("utf-16-le")})
    expect("refuses UTF-16", output, [f"{GAME}/game.log: is not plain text"])

    try:
        links = check({f"{GAME}/result.txt": "x"}, links=[(f"{GAME}/talk.log", "result.txt")])
    except OSError:  # Windows lets only some users make links
        if sys.platform != "win32":
            raise
        print("skipped: links, which this user may not make")
        return
    expect("refuses links", links, [f"{GAME}/talk.log: is not a regular file"])
    links = check({"other/x": "x"}, links=[("leagues", "other")])
    if links[1] != 1:
        sys.exit("leagues/ may be a link")
    print("ok: refuses a link in place of leagues/")


main()
