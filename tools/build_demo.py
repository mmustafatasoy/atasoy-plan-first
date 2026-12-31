"""Build the standalone, offline bilingual field guide from the shipped catalog."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from planfirst import __version__
from planfirst.diagnosis import diagnose
from planfirst.plans import guides
from planfirst.language import components
from tools.feature_demo import example


def diagnosis_examples():
    """Capture the same error with four distinct sets of evidence, in both languages."""
    error = "ENOSPC · No space left on device"
    cases = []
    for facts in ({}, {"bytes_free": 0, "inodes_free": 128},
                  {"bytes_free": 8388608, "inodes_free": 0},
                  {"bytes_free": 8388608, "inodes_free": 128}):
        tr = diagnose(error, facts, "tr")["primary"]
        en = diagnose(error, facts, "en")["primary"]
        cases.append({"id": tr["id"], "status": tr["status"], "facts": tr["facts"],
                      "tr": tr["hypothesis"], "en": en["hypothesis"]})
    return {"error": error, "cases": cases}


def inline_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--repo", default="mmustafatasoy/atasoy-plan-first", help="Published GitHub owner/repo for voluntary star link")
    cli.add_argument("--out", type=Path, default=Path("demo.html"))
    args = cli.parse_args()
    if args.repo and not re.fullmatch(r"[a-zA-Z0-9][\w-]*/[a-zA-Z0-9][\w.-]*", args.repo):
        cli.error("Enter owner/repo")
    template = Path(__file__).with_name("demo.template.html").read_text("utf-8")
    for g in guides():
        link = urlsplit(g["url"])
        if link.scheme != "https" or not link.hostname:
            raise ValueError("HTTPS source required")
    out = (template.replace("__REPO__", args.repo).replace("__VERSION__", __version__)
           .replace("__STEPS__", inline_json(example()))
           .replace("__DIAGNOSIS__", inline_json(diagnosis_examples()))
           .replace("__NORMALIZER__", inline_json(components()))
           .replace("__DATA__", inline_json(guides())))
    args.out.write_text(out, encoding="utf-8")


if __name__ == "__main__":
    main()
