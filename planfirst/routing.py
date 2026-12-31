"""Choose from an explicit capability and price table. Does not invoke models."""
from decimal import Decimal
import json
from pathlib import Path
import re

from .plans import fold
from .diagnosis import PATTERNS

TASKS = ("lookup","code","diagnose","design")
FIELDS = {"id","tasks","context","local","input_per_million","output_per_million"}


def _amount(value):
    if type(value) not in (float,int,str) or not re.fullmatch(r"\d{1,9}(?:\.\d{1,9})?",str(value)):
        raise ValueError("Geçersiz fiyat veya bütçe / Invalid price or budget.")
    return Decimal(str(value))


def validate(catalog):
    if not isinstance(catalog,list) or not 1<=len(catalog)<=128:
        raise ValueError("Model listesi 1–128 kayıt olmalı / Use 1–128 models.")
    seen = set()
    for item in catalog:
        if (not isinstance(item,dict) or set(item)!=FIELDS or
                not isinstance(item["id"],str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./:-]{0,95}",item["id"])
                or item["id"] in seen or type(item["local"]) is not bool
                or type(item["context"]) is not int or not 1<=item["context"]<=100_000_000
                or not isinstance(item["tasks"],list) or not item["tasks"]
                or not all(t in TASKS for t in item["tasks"])):
            raise ValueError("Geçersiz model tanımı / Invalid model specification.")
        _amount(item["input_per_million"])
        _amount(item["output_per_million"])
        seen.add(item["id"])
    return catalog


def read_catalog(path: Path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 128*1024:
        raise ValueError("Yerel model listesi gerekli / Select a local JSON file ≤128 KiB.")
    try:
        return validate(json.loads(path.read_text(encoding="utf-8-sig")))
    except (json.JSONDecodeError,RecursionError) as exc:
        raise ValueError("Geçersiz model listesi / Invalid model catalog.") from exc


def infer(query: str):
    if any(p.search(query) for p in PATTERNS.values()):
        return "diagnose"
    words = fold(query)
    if re.search(r"\b(?:debug\w*|diagnos\w*|error\w*|fail\w*|hata\w*|sorun\w*|calismiyor|coktu|neden|kok neden|crash\w*|enospc|traceback|modulenotfounderror)\b",words):
        return "diagnose"
    if re.search(r"\b(?:design\w*|tasar\w*|animasyon\w*|animation\w*|arayuz\w*|layout|mockup|ui|ux)\b",words):
        return "design"
    if re.search(r"\b(?:code|kod\w*|uygula\w*|yaz|refactor\w*|test\w*|implement\w*|fonksiyon\w*|function|build|add|ekle|fix|duzelt\w*|write)\b",words):
        return "code"
    return "lookup"


def choose_model(query: str, catalog: list, *, task: str="auto", input_tokens: int=1024,
                 output_tokens: int=512, local_only: bool=False, budget=None) -> dict:
    validate(catalog)
    if not query.strip() or len(query)>1024 or task not in (*TASKS,"auto"):
        raise ValueError("Geçersiz görev / Invalid task.")
    if any(type(x) is not int or not 0<x<=100_000_000 for x in (input_tokens,output_tokens)):
        raise ValueError("Token aralığı / Token range 1–100000000.")
    limit = _amount(budget) if budget is not None else None
    kind = infer(query) if task=="auto" else task
    reasons = {"task":0,"privacy":0,"context":0,"budget":0}
    selected = []
    for item in catalog:
        projected = (input_tokens*_amount(item["input_per_million"]) +
                     output_tokens*_amount(item["output_per_million"])) / Decimal(1_000_000)
        if kind not in item["tasks"]:
            reasons["task"] += 1
        elif local_only and not item["local"]:
            reasons["privacy"] += 1
        elif input_tokens+output_tokens>item["context"]:
            reasons["context"] += 1
        elif limit is not None and projected>limit:
            reasons["budget"] += 1
        else:
            selected.append((projected, not item["local"],item["context"],item["id"]))
    result = {"task":kind,"model":None,"input_tokens":input_tokens,
              "output_tokens":output_tokens,"cost":None,"rejected":reasons}
    if selected:
        amount,remote,window,name=min(selected)
        result.update(model=name,local=not remote,context=window,cost=format(amount,'f'))
    return result
