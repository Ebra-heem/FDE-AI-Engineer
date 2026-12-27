"""Load released prompts, and record a release after someone approves it.

prompts/release.json says which file and model are live and who approved them.
A prompt file that was edited without a new release is refused.

Usage:
  python prompt_store.py show support_reply
  python prompt_store.py release support_reply --model NAME --approved-by WHO --reason WHY
"""
import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

FOLDER = Path(__file__).with_name("prompts")


class NotReleased(RuntimeError):
    """The prompt on disk is not the prompt that was approved."""


@dataclass(frozen=True)
class Prompt:
    name: str
    text: str
    model: str
    version: str  # first 12 characters of the SHA-256; write this in every log


def read_text(path: Path) -> str:
    # Universal newlines: a Windows checkout gives the same text and hash
    return path.read_text(encoding="utf-8")


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_releases(folder: Path) -> dict:
    path = folder / "release.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def load(name: str, folder: Path = FOLDER) -> Prompt:
    """Return the released prompt, or raise NotReleased."""
    entry = read_releases(folder).get(name)
    if entry is None:
        raise NotReleased(f"{name} has no release")
    text = read_text(folder / f"{name}.txt")
    if fingerprint(text) != entry["sha256"]:
        raise NotReleased(f"{name}.txt was changed after approval")
    return Prompt(name, text, entry["model"], entry["sha256"][:12])


def release(name: str, model: str, approved_by: str, reason: str,
            folder: Path = FOLDER) -> dict:
    """Record the current file and model as the approved pair."""
    text = read_text(folder / f"{name}.txt")
    releases = read_releases(folder)
    releases[name] = {
        "sha256": fingerprint(text),
        "model": model,
        "approved_by": approved_by,
        "approved_on": date.today().isoformat(),
        "reason": reason,
    }
    (folder / "release.json").write_text(
        json.dumps(releases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return releases[name]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show").add_argument("name")
    new = commands.add_parser("release")
    new.add_argument("name")
    for option in ("--model", "--approved-by", "--reason"):
        new.add_argument(option, required=True)
    args = parser.parse_args(argv)
    if args.command == "release":
        release(args.name, args.model, args.approved_by, args.reason)
    try:
        prompt = load(args.name)
    except (NotReleased, FileNotFoundError) as err:
        print(f"REFUSED: {err}", file=sys.stderr)
        return 1
    print(f"{prompt.name} version={prompt.version} model={prompt.model}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
