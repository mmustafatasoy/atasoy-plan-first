"""Rank curated troubleshooting notes without sending the entire catalog to a model."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
from .language import fold, variants

DATA = Path(__file__).with_name("data")
PACKS = ("linux", "development", "operations", "engineering", "studio", "sysadmin", "devlab", "creator")
NOISE = set("the on in and a is an my for ve bir da de ile bu icin ne neden nasil why how linux ubuntu".split())

COMMON = NOISE | set(("that it of and with after before are at i while only from does this cant cannot can "
                      "have out my which not olsun hangi sonrasinda acik olarak yok olsa her zaman hatasi "
                      "sonucu sorun hata problem off dosya file ama var birsey her sadece seyi orada sonra ilgili yeni eski hangi bazi olarak belli oluyor oldugu yani yuzden nasil neden sadece neden artik gibi yapmak istiyorum aliyorum diyor zaman icinde gorunuyor kac sorun nedir diye basina").split())


@lru_cache(maxsize=1)
def guides() -> tuple[dict, ...]:
    records = []
    extra = json.loads((DATA / "search_terms.json").read_text("utf-8"))
    for name in PACKS:
        entries = json.loads((DATA / (name+".json")).read_text("utf-8"))
        for entry in entries:
            terms = list(dict.fromkeys([*entry["terms"],*extra.pop(entry["id"],[])]))
            records.append({**entry, "terms":terms, "pack": name})
    if extra:
        raise ValueError("Unknown guide for extra search terms.")
    return tuple(records)

def _prepare(entry, normalize=fold):
    names = {normalize(entry[k]) for k in ("id", "title_en", "title_tr")}
    terms = []
    for key in [entry["id"], *entry["terms"]]:
        phrase = normalize(key)
        pieces = frozenset(phrase.split())
        if pieces - NOISE:
            terms.append((phrase, pieces))
    vocabulary = {w for phrase in [*names, *(k for k,_ in terms)] for w in phrase.split()
                  if len(w)>=3 and w not in COMMON}
    return names, terms, vocabulary


@lru_cache(maxsize=1)
def _index():
    # Only public, bundled aliases live in memory. Never memoize a user query.
    return [(entry, _prepare(entry)) for entry in guides()]


@lru_cache(maxsize=1)
def _frequency():
    return Counter(word for _,(_,_,vocabulary) in _index() for word in vocabulary)


def _score(norm, words, prepared):
    names, terms, vocabulary = prepared
    if norm in names:
        return 10000
    if not words - NOISE:
        return 0
    quality = 0
    matched = set()
    for phrase, pieces in terms:
        if pieces <= words:
            if phrase==norm:
                return 9000
            exact = " " + phrase + " " in " " + norm + " "
            # Keep loose matches within a short span. Reversed, remote words
            # from two unrelated clauses should not outrank a local symptom.
            gap = 0
            if not exact:
                tokens = norm.split()
                span = len(pieces) + (3 if len(pieces)<3 else 9)
                if not any(pieces.issubset(tokens[i:i+span]) for i in range(len(tokens))):
                    continue
                # A number may qualify a unit, e.g. "CPU 98 derece".
                without_numbers = " ".join(w for w in tokens if not w.isdigit())
                exact = " " + phrase + " " in " " + without_numbers + " "
                gap = 0 if exact else 4
            quality = max(quality, 12 * len(pieces) + 3 * exact + min(6, len(phrase) / 5) - gap)
            matched.update(pieces)
    score = quality + min(6, len(matched))
    if len(matched)==1 and _frequency()[next(iter(matched))]==1:
        score=max(score,20)
    if score < 20 and len(words)>=3:
        # Break ties between generic product names using multiple clues.
        # A complete two-word phrase still takes precedence.
        common = words & vocabulary
        if len(common)>=2:
            weight = sum(3/(3+_frequency()[w]) for w in sorted(common))
            score = max(score,17+min(2.9,weight+0.3*len(common)))
    return score


@lru_cache(maxsize=1)
def _retrieval():
    # Keep postings and exact matches only for bundled terms. No user cache.
    exact,postings,localized={}, {}, []
    for pos,(entry,original) in enumerate(_index()):
        secondary=_prepare(entry,lambda s:variants(fold(s)))
        localized.append(secondary)
        for key in original[0]:
            exact[key]=pos
        for phrase,_ in original[1]:
            exact.setdefault(phrase,pos)
        for item in [original,secondary]:
            all_words=set(item[2])
            for _,words in item[1]:
                all_words.update(words)
            for word in all_words-NOISE:
                postings.setdefault(word,set()).add(pos)
    return exact,postings,localized


def _combined(raw,words,prepared,other,expanded,secondary):
    base=_score(raw,words,prepared)
    if base>=9000:
        return base
    variant=_score(other,expanded,secondary)
    if variant>=9000:
        return max(base,45)
    return max(base,variant*0.94)


def score(query, entry):
    raw=fold(query)
    other=variants(raw)
    return _combined(raw,set(raw.split()),_prepare(entry),other,set(other.split()),
                     _prepare(entry,lambda s:variants(fold(s))))


def match(query: str, limit=1):
    if not query.strip() or len(query) > 512:
        raise ValueError("Use a short query (1–512 characters).")
    raw=fold(query)
    exact,postings,localized=_retrieval()
    if limit==1 and raw in exact:
        return [guides()[exact[raw]]]
    words=set(raw.split())
    other=variants(raw)
    expanded=set(other.split())
    options=set()
    for word in words | expanded:
        options.update(postings.get(word,()))
    if raw in exact:
        options.add(exact[raw])
    scores=[]
    for i in sorted(options):
        entry,prepared=_index()[i]
        rating=_combined(raw,words,prepared,other,expanded,localized[i])
        if rating>0:
            scores.append((rating,entry))
    scores.sort(key=lambda pair:-pair[0])
    return [entry for _,entry in scores[:max(1,min(5,limit))]]


def plan(query: str, lang: str="tr") -> str:
    if lang not in ('en','tr'):
        raise ValueError("Use tr or en.")
    result = match(query,3)
    tr = lang == "tr"
    if not result:
        # A broad topic is useful for discovery but too vague for a diagnosis.
        topic = set(fold(query).split()) - NOISE
        if len(topic)==1:
            related = [g for g in guides()
                       if topic & set(fold(" ".join([g["id"], *g["terms"]])).split())]
            if related:
                header = "Belirtiyi daralt. İlgili başlıklar" if tr else "Narrow the symptom. Related topics"
                return header + "\n" + "\n".join(
                    g["id"] + " · " + g["title_"+lang] for g in related[:5])
        return ("Hazır rehber eşleşmedi. Beklenen davranışı, sürümü ve ilk ilgili hata satırını belirle. "
                "Kaynakta veya yerel belgelerde bu ifadeyi ara. Kanıt gelmeden değişiklik yapma."
                if tr else "No guide matched. Identify the expected behavior, version and first relevant error. "
                "Search project excerpts or local documentation before proposing changes.")
    g = result[0]
    weak = score(query,g)<20
    alternatives = ""
    if weak:
        alternatives = ("\nOlası konu. Belirtiyi doğrula." if tr else "\nPossible topic. Confirm the symptom.")
        if len(result)>1:
            alternatives += (" Diğer adaylar · " if tr else " Other candidates · ") + ", ".join(t["id"] for t in result[1:])
    labels = ("İlk kontrol","İnceleme önerileri","Doğrulama","Kaynak") if tr else (
        "First check","Suggested checks","Verification","Source")
    return "\n".join((
        g["title_"+lang]+"  ["+g["id"]+"]"+alternatives,
        labels[0]+" · "+g["check_"+lang],
        labels[1]+"\n"+"\n".join("  "+cmd for cmd in g["commands"]),
        labels[2]+" · "+g["verify_"+lang],
        labels[3]+" · "+g["url"],
    ))
