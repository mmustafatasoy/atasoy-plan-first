"""Offer a manual excerpt and an optional candidate Ubuntu URL, without network I/O."""
import re
from .local import manual_excerpt

RELEASES = {"22.04": "jammy", "24.04": "noble", "26.04": "resolute"}

def lookup(name: str, section: int=1, keyword: str="", ubuntu: str="") -> str:
    if not re.fullmatch(r"[a-zA-Z0-9_+][a-zA-Z0-9._+-]{0,126}", name):
        raise ValueError("Specify a manual name, not a path.")
    if type(section) is not int or not 1 <= section <= 9:
        raise ValueError("Manual sections range from 1 to 9.")
    if ubuntu and ubuntu not in RELEASES:
        raise ValueError("Select " + ", ".join(RELEASES))
    excerpt = manual_excerpt(name, section, keyword)
    if not excerpt:
        excerpt = "Yerel kesit bulunamadı / No local excerpt."
    lines = [f"{name}({section})", excerpt]
    if ubuntu:
        slug = RELEASES[ubuntu]
        lines.append(f"Ubuntu {ubuntu} · olası bağlantı / unverified URL")
        lines.append(f"https://manpages.ubuntu.com/manpages/{slug}/man{section}/{name}.{section}.html")
    return "\n".join(lines)
