#!/usr/bin/env python3
"""check.py [FOLDER...] : checks these folders, or all of leagues/. Exits with 1 if it finds something.

There are only the files listed here, none of them is too big, every full transcript unpacks,
and no text has personal details: home folders, email addresses or the seat tokens of a table.
Paths in the container, such as /repo and /var/tmp, are the same for everyone, so they may stay.

scripts/share.py of cedh-agents runs this before it uploads anything, and GitHub runs it again."""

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
PERSONAL = (
    ("a home folder", r"[\\/](?:users|home)[\\/]+[^\s\\/\"'`<>|]+"),
    # .claude/projects/C--Users-NAME-code or -home-NAME-code
    ("a home folder", r"(?:\b[a-z]-|[\\/])-(?:users|home)-[^\s\\/\"'`<>|]+"),
    ("an email address", r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b"),
    ("a seat token", r"(?<![0-9a-f])[0-9a-f]{16}-(?:8099|810[0-8])(?!\d)"),
)
PERSONAL = [(what, re.compile(pattern, re.IGNORECASE)) for what, pattern in PERSONAL]


def unpack(packed):
    unpacker = lzma.LZMADecompressor(memlimit=256 * MB)
    data = unpacker.decompress(packed, max_length=UNPACKED + 1)
    if len(data) > UNPACKED:
        raise ValueError(f"unpacks to more than {UNPACKED // MB} MB")
    if not unpacker.eof or unpacker.unused_data:
        raise ValueError("is cut off, or has something after its end")
    return data


def findings(path, name):
    """What is wrong with one file, each time with the line, or None for the whole file."""
    limit = next((most for files, most in FILES.items() if re.fullmatch(files, name)), None)
    if limit is None or path.is_symlink():
        yield None, "does not belong here"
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
    for number, line in enumerate(text.split("\n"), 1):
        for what, pattern in PERSONAL:
            for match in pattern.finditer(line):
                yield number, f"has {what}: {match[0]}"


def main():
    folders = [Path(folder).resolve() for folder in sys.argv[1:]]
    if not folders and (ROOT / "leagues").is_dir():
        folders = [ROOT / "leagues"]
    checked = found = 0
    for folder in folders:
        if not folder.is_dir():
            sys.exit(f"There is no folder {folder}")
        for path in sorted(folder.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            name = path.relative_to(ROOT).as_posix()
            checked += 1
            for line, problem in findings(path, name):
                print(f"{name}{f':{line}' if line else ''}: {problem}")
                found += 1
    print(f"{checked} files checked, {found} problems found")
    sys.exit(found > 0)


sys.stdout.reconfigure(errors="backslashreplace")  # Windows cannot print every character
main()
