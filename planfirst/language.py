"""Conservative Turkish word variants. No remote model or query history."""
from functools import lru_cache
from pathlib import Path
import json
import re
import unicodedata


def fold(text: str) -> str:
    raw=unicodedata.normalize("NFKD", text.casefold().replace("ı","i"))
    return " ".join(re.findall(r"[a-z0-9]+","".join(c for c in raw if not unicodedata.combining(c))))


@lru_cache(maxsize=1)
def components():
    data=json.loads((Path(__file__).with_name("data")/"turkish.json").read_text("utf-8"))
    lookup={fold(v):k for k,values in data["synonyms"].items() for v in values}
    lookup.update({fold(k):v for k,v in data["typos"].items() if " " not in k})
    # Only listed nouns and product names are inflected. Avoid stripping
    # endings from arbitrary flags, ids, function names or error codes.
    roots=set(fold(data["roots"]+" "+data["tools"]).split())
    suffixes="i u si su yi yu mi mu im um imi umu imiz umuz in un nin nun sinin sunun siyle uy la le de da te ta den dan ten tan e a ye ya ini unu ine ina inda inde unda unde inden indan undan unden imda imde umda umde imden imdan umden umdan ler lar leri lari lerim larim lerin larin lerini larini lerde larda lerden lardan daki deki teki taki da ki yla yle iyla iyle li lu lik luk siz suz".split()
    return lookup, sorted(roots),suffixes


@lru_cache(maxsize=1)
def lexicon():
    base,roots,suffixes=components()
    lookup=dict(base)
    for root in roots:
        replacement=lookup.get(root,root)
        for suffix in suffixes:
            lookup.setdefault(root+suffix,replacement)
    return lookup


def variants(norm):
    table=lexicon()
    return " ".join(table.get(w,w) for w in norm.split())
