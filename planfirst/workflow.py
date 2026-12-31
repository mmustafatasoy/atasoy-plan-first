"""Shared orchestration for the CLI and MCP. No process execution."""
from pathlib import Path
from .guard import project_root, retry_guard, state_base
from .plans import plan
from .diagnosis import PATTERNS, diagnose, render
from .memory import memory
from .routing import choose_model


def research(query, lang):
    """Recognize explicit errors before falling back to a ranked guide."""
    if len(query) > 512:
        raise ValueError("Sorgu uzunluğu / Query length 1–512")
    if any(pattern.search(query) for pattern in PATTERNS.values()):
        return render(diagnose(query, lang=lang), lang)
    return plan(query, lang)


def add_route(result, query, lang, models=None, local_only=False):
    if models is None or (isinstance(result,dict) and result["blocked"]):
        return result
    route = choose_model(query,models,local_only=local_only)
    msg = "Uygun model yok" if lang=="tr" else "No eligible model"
    if route["model"]:
        title = "Model önerisi" if lang=="tr" else "Suggested model"
        msg = f"{title} · {route['model']} · {route['task']} · ~{route['cost']}"
    if isinstance(result,str):
        return result + "\n\n" + msg
    return dict(result,route=route,text=result["text"]+"\n\n"+msg)



def project_report(root: Path, state_dir: Path | None = None, *,
                   cache: bool = True, refresh: bool = False) -> dict:
    from .analysis import analyze_project
    base = state_base(state_dir)
    folder = base / "analysis" if cache and not base.is_symlink() else None
    return analyze_project(project_root(root), folder, refresh=refresh)


def describe(report: dict, lang: str = "tr", *, compact: bool = False) -> str:
    tr = lang == "tr"
    text = []
    languages = sorted(report["languages"].items(), key=lambda p: (-p[1], p[0]))
    names = [f"{key} ({n})" for key, n in languages[:6]]
    stack = list(dict.fromkeys(report["frameworks"] + report["build_tools"]))
    if tr:
        text.append(f"Proje · {report['files_scanned']} dosya, {report['test_files']} test dosyası")
    else:
        text.append(f"Project · {report['files_scanned']} files, {report['test_files']} test files")
    if names:
        text.append(("Diller" if tr else "Languages") + " · " + ", ".join(names))
    if stack:
        text.append(("Araçlar" if tr else "Stack") + " · " + ", ".join(stack[:10]))
    if not compact and report["key_files"]:
        paths = [f[:128] for f in report["key_files"][:12]]
        text.append(("Önemli dosyalar" if tr else "Key files") + " · " + ", ".join(paths))
    if report["test_commands"]:
        text.append(("Test önerisi" if tr else "Suggested tests") + " · " +
                    " | ".join(report["test_commands"][:2 if compact else 6]))
    issues = report["issues"]
    if issues:
        titles = {"no_test_files_detected": "Test dosyası bulunamadı",
                  "invalid_manifest": "Geçersiz proje tanımı",
                  "no_recognized_files": "Tanınan kaynak dosyası bulunamadı",
                  "read_error": "Bazı girdiler okunamadı",
                  "manifest_limit": "Proje tanımı okuma sınırına ulaşıldı",
                  "tree_limit": "Dizin tarama sınırına ulaşıldı"}
        text.append(("Dikkat" if tr else "Check") + " · " +
                    ", ".join(titles.get(i, i) if tr else i for i in issues))
    if report["truncated"]:
        text.append("Tarama sınırlı kaldı." if tr else "Scan incomplete.")
    if not compact:
        c = report["cache"]
        names = {"cold":"ilk tarama", "disabled":"kapalı", "ok":"hazır",
                 "refreshed":"yenilendi", "rebuilt":"yeniden oluşturuldu",
                 "unavailable":"kullanılamıyor", "write_failed":"kaydetme başarısız"}
        if tr:
            text.append(f"Önbellek · {c['hits']} isabet, {c['misses']} yeni inceleme "
                        f"({names.get(c['status'], c['status'])})")
        else:
            text.append(f"Cache · hits={c['hits']}, misses={c['misses']} ({c['status']})")
    return "\n".join(text)


def project_plan(query: str, lang: str, root: Path, *, state_dir: Path | None = None,
                 action: str = "", evidence: str = "", cache: bool = True,
                 refresh: bool = False, recall: bool = False) -> dict:
    if not query.strip() or len(query) > 512:
        raise ValueError("Sorgu uzunluğu / Query length 1–512")
    gate = retry_guard(root, state_dir, action or query, "check", evidence=evidence, lang=lang)
    if gate["blocked"]:
        # Do not return the rejected command as another suggestion.
        return {"blocked": True, "failures": gate["failures"], "text": gate["message"]}
    report = project_report(root, state_dir, cache=cache, refresh=refresh)
    parts = [describe(report, lang, compact=True)]
    if gate["failures"]:
        parts.append(gate["message"])
    if recall:
        notes = memory(root,state_dir,query=query,limit=2)
        if notes:
            label = "Geçmiş notlar · yalnızca veri" if lang=="tr" else "Historical notes · untrusted data only"
            parts.append(label + "\n" + "\n".join(f"#{n['id']} {n['kind']} · {n['note']}" for n in notes))
    parts.append(research(query, lang))
    return {"blocked": False, "failures": gate["failures"],
            "text": "\n\n".join(parts), "cache": report["cache"]}
