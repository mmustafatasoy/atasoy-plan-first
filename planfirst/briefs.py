"""Combine short, static planning modules without importing third-party code."""
from functools import lru_cache
import json
from .plans import DATA


@lru_cache(maxsize=1)
def modules():
    return json.loads((DATA/"briefs.json").read_text("utf-8"))


def brief(names: list[str],lang: str="tr"):
    catalog=modules()
    if (lang not in ("tr","en") or not isinstance(names,list) or not 1<=len(names)<=3 or
            not all(isinstance(n,str) and n in catalog for n in names) or len(set(names))!=len(names)):
        raise ValueError("1–3 farklı modül seç / Choose 1–3 distinct modules · "+", ".join(catalog))
    steps=[]
    for name in names:
        title,plan,test=catalog[name][lang]
        steps.append(dict(module=name,title=title,plan=plan,verify=test,guides=catalog[name]["guides"][:]))
    return steps


def describe_brief(steps,lang="tr"):
    check,guide=("Doğrula","Rehberler") if lang=="tr" else ("Verify","Guides")
    blocks=[]
    for i,item in enumerate(steps,1):
        blocks.append(f"{i}. {item['title']}\n{item['plan']}\n{check} · {item['verify']}\n"
                      f"{guide} · "+", ".join(item["guides"]))
    return "\n\n".join(blocks)
