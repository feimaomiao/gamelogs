#!/usr/bin/env python3
"""check.py [--private WORD]... [FOLDER...] : checks these folders, or all of leagues/. Exits with 1 if it finds something.

There are only the files listed here, none of them is too big, every full transcript unpacks,
and no text and no file name has what KINDS lists, or a WORD as a whole word, in any case. It reports the file,
the line and the kind, never the text. In a full transcript, it counts the lines after unpacking.
Paths in the container, such as /repo and /var/tmp, are the same for everyone, so they may stay.

scripts/share.py of cedh-agents runs this before it uploads anything, and GitHub runs it again."""

import argparse
import lzma
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MB = 1024 * 1024
UNPACKED = 64 * MB  # the longest game so far has 3.5 MB
FULL = "transcript-full.log.xz"
LEAGUE = r"leagues/[0-9]{8}-[0-9]{4}-[0-9a-f]{4}/"
GAME = LEAGUE + r"game-(0|[1-9][0-9]*)/"
FILES = {  # the most bytes that each may have
    LEAGUE + r"(README\.md|pilots\.txt|seating\.csv|results\.csv|pilot_results\.csv)": MB // 2,
    LEAGUE + r"notebooks/pilots/pilot-[0-9]+/[a-z-]+\.md": MB // 2,
    LEAGUE + r"notebooks/by-pilot/[a-z0-9][a-z0-9._-]*/pilot-[0-9]+/[a-z-]+\.md": MB // 2,
    GAME + r"(result\.txt|talk\.log|pilots\.json)": MB // 2,
    GAME + r"(transcript\.log|game\.log)": 8 * MB,
    GAME + re.escape(FULL): 8 * MB,
}
SEP = r"(?:[\\/]|%(?:25)*(?:5c|2f))"  # a slash of a path, also as web addresses write it
# Follows the first character of a word. Before it is no letter or digit, unless they belong to a line break
# written as \n, or to a code such as %5C.
FIRST = r"(?:(?<![^\W_].)|(?<=\\[nrt].)|(?<=%[0-9a-f]{2}.))"
# The part of a web address in which /home/ and /users/ are harmless. It ends before a ?.
WEB = re.compile(r"(?:https?://|(?<![\w./\\-]))(?:[\w-]+\.)+[a-z]{2,}(?::\d+)?/[\w.~/+#@!-]*")


def kind(what, pattern, web=True):
    """web says if the pattern also counts inside web addresses."""
    return what, re.compile(pattern), web


# The patterns are in lower case, because problems() makes the line so. This is several times faster than IGNORECASE,
# most of all for patterns that begin with a rare character. A repeat such as {0,200} has an end, because a long line
# without spaces would otherwise take minutes.
KINDS = (
    # C:\Users\NAME, /home/NAME and C%3A%5CUsers%5CNAME
    kind(
        "a home folder",
        rf"{SEP}(?:users|home|documents(?: |%20|\+)and(?: |%20|\+)settings){SEP}+\w",
        web=False,
    ),
    # -Users-NAME-code, C--Users-NAME-code and -mnt-c-Users-NAME: how Claude Code names the folder of a project
    kind(
        "a home folder",
        r"-(?:(?<![\w-]-)|(?<=\\[nrt]-)|(?<=[a-z]-)(?<![\w-].-)-)(?:[\w.-]{0,200}-)?(?:users|home)-\w",
    ),
    # .claude/projects/D--Work-NAME, for folders outside the home folder
    kind("a project folder", rf"\.claude{SEP}+projects{SEP}+[\w-]"),
    # D:\Work\NAME. The table runs on Linux, so every Windows path comes from somebody's computer.
    kind("a path on a drive", rf"[a-z](?=[:%]){FIRST}(?::|%(?:25)*3a){SEP}+\w", web=False),
    # The same drives in WSL and Git Bash, and disks on macOS and Linux
    kind(
        "a path on a drive",
        rf"{SEP}(?<![\w.~]/)(?:(?:mnt|cygdrive){SEP}[a-z]|[cde]|volumes|(?:run{SEP})?media){SEP}\w",
        web=False,
    ),
    # \\HOST\share, which is not \\n after a word, and addresses of files
    kind(
        "a network share or a local file",
        r"\\\\(?<![^\s\"'`(\[{<=:,]..)\\*[\w.$-]+\\+\w|%5c%5c[\w.$-]+%5c\w|(?:file|smb)://",
    ),
    # Not git@github.com:OWNER/REPO, which is the same for everyone, and not noreply@
    kind(
        "an email address",
        r"(?:@(?<=[\w.+-]@)|%40(?<=[\w.+-]%40))(?<!\bnoreply@)(?!(?<=\bgit@)git(?:hub|lab)\.com\b)"
        r"[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}(?!\w)",
    ),
    # NAME@HOST:~/code, as a shell prompt or scp has it. The container's own prompt is root@.
    kind("a login", r"@(?<=[\w.-]@)(?<!\broot@)[\w.-]+:[~/]"),
    # The start of a key says who made it: Anthropic, OpenAI, OpenRouter and others, GitHub, GitLab, AWS, Google,
    # Slack, Hugging Face, Groq, xAI, npm. Last is a JWT, which the logins of coding agents use.
    kind(
        "a key",
        r"sk-(?:ant|proj|or-v1)-[\w-]{8}|sk-(?<![^\W_]sk-)(?=[\w-]{0,200}\d)[\w-]{20}|gh[a-z]_\w{20}|github_pat_\w{20}"
        r"|glpat-[\w-]{20}|a[ks]ia[0-9a-z]{16}|aiza[\w-]{30}|gocspx-[\w-]{20}|ya29\.[\w-]{20}|xox[a-z]-[\w-]{10}"
        r"|hf_\w{30}|gsk_\w{30}|xai-\w{30}|npm_\w{30}|eyj[\w-]{10,1000}\.eyj[\w-]{10}",
    ),
    kind("a key", r"-----begin [a-z ]*private key"),
    # api_key=..., OPENAI_KEY=... and password: ... A "token" alone is a word of the game.
    kind(
        "a password",
        r"(?:(?:api|secret|access)[_-]?(?:key|token)|_key|passw(?:or)?d)[\"']?\s*[:=]\s*[\"']?"
        r"(?=[^\s\"']{0,200}\d)[\w/+.-]{12}",
    ),
    # Authorization: Bearer ..., Authorization: Basic ... and https://NAME:PASSWORD@HOST
    kind(
        "a password", r"(?:bearer|basic)\s+(?=[^\s\"']{0,200}\d)[\w/+.-]{20}|://[^\s/:@]+:[^\s/@]+@"
    ),
    # start.sh of cedh-agents makes one for each seat: random, and the port of table 1 to 10
    kind("a seat token", r"-(?:8099|810[0-8])(?!\d)(?<=[0-9a-f]{16}-....)"),
)


def private(words):
    """Names that only the computer which shares knows.

    ALICE, alice_1, alice2, alices-laptop and alice-smith have alice, but malice and alicebot do not."""
    words = [" ".join(re.split(r"[\s_.-]+", word.lower())).strip() for word in words]
    names = "|".join(
        re.escape(word[0]) + FIRST + r"[\s_.-]+".join(map(re.escape, word[1:].split(" ")))
        for word in filter(None, words)
    )
    return [kind("a private name", rf"(?:{names})s?\d*(?![^\W_])")] if names else []


def problems(line, kinds):
    """What a line has that is private. It never has the text itself, because the log of the check is public too."""
    line = line.lower()
    has = (
        what
        for what, pattern, web in kinds
        if pattern.search(line) and (web or pattern.search(WEB.sub(" ", line)))
    )
    return list(dict.fromkeys(has))


def unpack(packed):
    unpacker = lzma.LZMADecompressor(memlimit=256 * MB)
    data = unpacker.decompress(packed, max_length=UNPACKED + 1)
    if len(data) > UNPACKED:
        raise ValueError(f"unpacks to more than {UNPACKED // MB} MB")
    if not unpacker.eof or unpacker.unused_data:
        raise ValueError("is cut off, or has something after its end")
    return data


def findings(path, name, kinds):
    """What is wrong with one file, each time with the line, or None for the whole file."""
    for what in dict.fromkeys(what for part in name.split("/") for what in problems(part, kinds)):
        yield None, f"has {what} in its name"
    limit = next((most for files, most in FILES.items() if re.fullmatch(files, name)), None)
    if limit is None:
        yield None, "does not belong here"
        return
    if path.is_symlink() or not path.is_file():
        yield None, "is not a regular file"
        return
    if path.stat().st_size > limit:
        yield None, f"has more than {limit // 1024} KB"
        return
    data = path.read_bytes()
    try:
        text = (unpack(data) if path.name == FULL else data).decode("utf-8")
    except (lzma.LZMAError, ValueError) as error:  # also if it is not UTF-8
        yield None, f"cannot be read: {error}"
        return
    if "\0" in text:  # UTF-16 can pass as UTF-8, and then no pattern fits
        yield None, "is not plain text"
        return
    lines = text.split("\n")
    # A transcript repeats most of its lines, so each different one is searched once.
    found = {line: has for line in set(lines) if (has := problems(line, kinds))}
    for number, line in enumerate(lines, 1):
        for what in found.get(line, ()):
            yield number, f"has {what}"


def shown(name, kinds):
    """The name of a file for the log, without private parts and control characters."""
    parts = ("***" if problems(part, kinds) else part for part in name.split("/"))
    return ascii("/".join(parts))[1:-1]


def main():
    args = argparse.ArgumentParser(usage="check.py [--private WORD]... [FOLDER...]")
    args.add_argument("--private", action="append", default=[])
    args.add_argument("folders", nargs="*", type=Path)
    args = args.parse_intermixed_args()
    kinds = [*KINDS, *private(args.private)]
    folders = args.folders
    if not folders:
        # In any spelling, because otherwise nobody would see what is in Leagues/.
        folders = [path for path in ROOT.iterdir() if path.name.lower() == "leagues"]
    checked = found = 0
    for folder in folders:
        if folder.is_symlink() or not folder.is_dir():
            sys.exit(f"{folder} is not a folder")
        folder = folder.resolve()
        if ROOT not in folder.parents:
            sys.exit(f"{folder} is not in {ROOT}")
        for path in (folder, *sorted(folder.rglob("*"))):
            # Git keeps no empty folders, so one of these is a link to another repository.
            if path.is_dir() and not path.is_symlink() and any(path.iterdir()):
                continue
            name = path.relative_to(ROOT).as_posix()
            checked += 1
            for line, problem in findings(path, name, kinds):
                print(f"{shown(name, kinds)}{f':{line}' if line else ''}: {problem}")
                found += 1
    print(f"{checked} files checked, {found} problems found")
    sys.exit(found > 0)


main()
