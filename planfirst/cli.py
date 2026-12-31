import argparse
import json
from pathlib import Path
import sqlite3
import sys
from . import __version__
from .context import search_context
from .docs import build_index, search_docs
from .local import local_stats, local_search
from .plans import guides
from .diagnosis import diagnose, render
from .defense import review, describe_review
from .templates import create, templates, TEMPLATES
from .briefs import brief, describe_brief, modules
from .memory import memory, KINDS
from .routing import choose_model, read_catalog, TASKS
from .usage import load_usage, dashboard, display
from .manuals import lookup, RELEASES
from .guard import retry_guard
from .workflow import describe, project_plan, project_report, research, add_route

def parser():
    app = argparse.ArgumentParser(prog="planfirst",description="Atasoy Plan First · Önce incele / Research first")
    app.add_argument("--version",action="version",version=__version__)
    sub = app.add_subparsers(required=True,dest="action")
    for name,helptext in (
        ("plan","İnceleme planı / Get one diagnostic plan"),
        ("templates","Şablonlar / List starter projects"),
        ("template","Yeni klasöre şablon çıkar / Create a starter in a new directory"),
        ("brief","Tasarım ve test planı / Combine planning modules"),
        ("defense","Yerel HTTPS ayar özeti / Offline HTTPS settings review"),
        ("diagnose","Hata ve ölçümleri karşılaştır / Check error evidence"),
        ("memory","Proje notlarını yönet / Manage project notes"),
        ("route","Model öner / Recommend a model"),
        ("usage","Token ve başarı raporu / Paired token and outcome report"),
        ("analyze","Otomatik proje analizi / Inspect a project without running code"),
        ("guard","Tekrar denetimi / Check or report a retry outcome"),
        ("topics","Rehberler / List built-in guides"),
        ("stats","Yerel kapsam / Local inventory counts"),
        ("local","Yerel kılavuz ve paketler / Find local Linux references"),
        ("man","Yerel kılavuz kesiti / Read an installed manual excerpt"),
        ("context","Kaynak kodunda ara / Find literal source excerpts"),
        ("index","Yeni belge dizini / Create a new offline docs index"),
        ("docs","Belge dizininde ara / Search a docs index"),
        ("mcp","MCP stdio sunucusu / Serve local tools over stdio")
    ):
        cmd = sub.add_parser(name,help=helptext,description=helptext)
        if name in {"plan","local","context","docs","route"}:
            cmd.add_argument("query")
        if name in {"plan","topics","analyze","guard","diagnose","usage","defense","brief","templates"}:
            cmd.add_argument("--lang",choices=("tr","en"),default="tr")
        if name in {"index","context","mcp"}:
            cmd.add_argument("--root",type=Path,required=name!="mcp",help="Trusted shareable folder")
        if name in {"index","docs","mcp"}:
            cmd.add_argument("--db",type=Path,required=name!="mcp",help="Local Plan First index")
        if name in {"analyze","guard","plan","memory"}:
            cmd.add_argument("--root",type=Path,required=name!="plan",
                             help="Proje klasörü / Project folder")
        if name in {"analyze","guard","plan","mcp","memory"}:
            cmd.add_argument("--state-dir",type=Path,help="Özel durum klasörü / Private directory outside project")
        if name in {"analyze","plan","mcp"}:
            flags = cmd.add_mutually_exclusive_group()
            flags.add_argument("--no-cache",action="store_true",help="Analiz önbelleğini kapat / Disable analysis cache")
            if name != "mcp":
                flags.add_argument("--refresh",action="store_true",help="Yeniden analiz et / Force reclassification")
        if name in {"guard","plan"}:
            cmd.add_argument("--evidence",default="",help="Değişen koşul / Evidence of changed conditions")
        if name in {"plan","mcp"}:
            cmd.add_argument("--memory",action="store_true",help="Proje notlarını kullan / Enable project notes")
        if name in {"route","plan","mcp"}:
            cmd.add_argument("--models",type=Path,required=name=="route",help="Model listesi / JSON model catalog")
            cmd.add_argument("--local-only",action="store_true",help="Yerel modelleri seç / Only recommend local models")
        if name=="mcp":
            cmd.add_argument("--usage-file",type=Path,help="Yerel kullanım verisi / Trusted local usage CSV")
        if name=="route":
            cmd.add_argument("--task",choices=("auto",*TASKS),default="auto")
            cmd.add_argument("--input-tokens",type=int,default=1024)
            cmd.add_argument("--output-tokens",type=int,default=512)
            cmd.add_argument("--budget",help="İstek bütçesi / Maximum projected cost")
        if name=="usage":
            cmd.add_argument("--csv",type=Path,required=True)
            cmd.add_argument("--html",type=Path,help="Yeni panel dosyası / New HTML output")
            cmd.add_argument("--demo",action="store_true",help="Örnek veri etiketi / Label as sample data")
        if name=="template":
            cmd.add_argument("name",choices=tuple(TEMPLATES))
            cmd.add_argument("--out",type=Path,required=True,help="Yeni dizin / New directory")
        if name=="brief":
            cmd.add_argument("modules",nargs="+",choices=tuple(modules()))
        if name=="defense":
            cmd.add_argument("--owned-domain",required=True,help="Kendi alan adın / Your exact domain")
            cmd.add_argument("--settings",type=Path,required=True,help="Yerel ayar özeti / Local sanitized JSON")
        if name=="diagnose":
            cmd.add_argument("error",nargs="?",default="-",help="Hata veya - / Error or - for stdin")
            cmd.add_argument("--facts",default="{}",help="Ölçümler / JSON object containing measurements")
        if name=="memory":
            cmd.add_argument("event",choices=("add","list","remove"))
            cmd.add_argument("--kind",choices=KINDS,default="decision")
            cmd.add_argument("--note",default="",help="Tek satır / One line")
            cmd.add_argument("--id",type=int,default=0)
            cmd.add_argument("--query",default="")
            cmd.add_argument("--limit",type=int,default=10)
        if name=="guard":
            cmd.add_argument("action_name",help="Sabit adım adı / Stable action label")
            cmd.add_argument("--event",choices=("check","fail","success"),default="check")
            cmd.add_argument("--error",default="",help="Kısa hata, standart girdi için - / Error text or - for stdin")
        if name=="plan":
            cmd.add_argument("--action",dest="action_name",default="",help="Tekrar denetimi için adım adı / Action label")
        if name=="man":
            cmd.add_argument("name")
            cmd.add_argument("--section",type=int,default=1)
            cmd.add_argument("--keyword",default="")
            cmd.add_argument("--ubuntu",choices=tuple(RELEASES),default="")
        if name=="context":
            cmd.add_argument("--max-chars",type=int,default=2400)
            cmd.add_argument("--focus",action="store_true",help="Yalnız eşleşen satırlar / Only matching lines")
        if name!="mcp":
            cmd.add_argument("--json",action="store_true")
    return app

def run(args):
    mode=args.action
    if mode=="templates":
        return templates(args.lang)
    if mode=="template":
        return create(args.name,args.out)
    if mode=="brief":
        return brief(args.modules,args.lang)
    if mode=="defense":
        return review(args.owned_domain,args.settings,args.lang)
    if mode=="diagnose":
        error = sys.stdin.read(16385) if args.error=="-" else args.error
        try:
            facts = json.loads(args.facts) if len(args.facts)<=4096 else None
        except (json.JSONDecodeError,RecursionError):
            facts = None
        if not isinstance(facts,dict):
            raise ValueError("Ölçümler bir JSON nesnesi olmalı / Expected a JSON object for --facts.")
        return diagnose(error,facts,args.lang)
    if mode=="memory":
        return memory(args.root,args.state_dir,args.event,kind=args.kind,note=args.note,
                      entry_id=args.id,query=args.query,limit=args.limit)
    if mode=="route":
        return choose_model(args.query,read_catalog(args.models),task=args.task,
                            input_tokens=args.input_tokens,output_tokens=args.output_tokens,
                            local_only=args.local_only,budget=args.budget)
    if mode=="usage":
        groups = load_usage(args.csv)
        if args.html:
            dashboard(args.html,groups,demo=args.demo or args.csv.name=="usage-demo.csv")
        return groups
    if mode=="plan":
        if args.local_only and not args.models:
            raise ValueError("--local-only requires --models.")
        catalog = read_catalog(args.models) if args.models else None
        if args.root is not None:
            result = project_plan(args.query,args.lang,args.root,state_dir=args.state_dir,
                                  action=args.action_name,evidence=args.evidence,
                                  cache=not args.no_cache,refresh=args.refresh,recall=args.memory)
        else:
            if args.action_name or args.evidence or args.refresh or args.state_dir or args.no_cache or args.memory:
                raise ValueError("Proje seçenekleri --root gerektirir / Project options require --root")
            result = research(args.query,args.lang)
        return add_route(result,args.query,args.lang,catalog,args.local_only)
    if mode=="analyze":
        return project_report(args.root, args.state_dir, cache=not args.no_cache, refresh=args.refresh)
    if mode=="guard":
        error = args.error
        if error == "-" and args.event == "fail":
            error = sys.stdin.read(8193)
        return retry_guard(args.root, args.state_dir, args.action_name, args.event,
                           error, args.evidence, args.lang)
    if mode=="topics":
        return [dict(id=g['id'],title=g['title_'+args.lang],pack=g['pack']) for g in guides()]
    if mode=="stats":
        return dict(guides=len(guides()),**local_stats())
    if mode=="man":
        return lookup(args.name, args.section, args.keyword, args.ubuntu)
    if mode=="local":
        return local_search(args.query)
    if mode=="context":
        return search_context(args.root,args.query,args.max_chars,focus=args.focus)
    if mode=="index":
        return build_index(args.root,args.db)
    if mode=="docs":
        return search_docs(args.db,args.query)
    if mode=="mcp":
        from .server import create_server
        create_server(args.root, args.db, state_dir=args.state_dir,
                      cache=not args.no_cache,recall=args.memory,models=args.models,
                      local_only=args.local_only,usage_file=args.usage_file).run(transport="stdio")
        return None

def main(argv=None):
    args=parser().parse_args(argv)
    try:
        result=run(args)
        if result is None:
            return 0
        if args.json:
            print(json.dumps(result,ensure_ascii=False))
        elif isinstance(result,str):
            print(result)
        elif args.action=="brief":
            print(describe_brief(result,args.lang))
        elif args.action=="defense":
            print(describe_review(result,args.lang))
        elif args.action=="diagnose":
            print(render(result,args.lang))
        elif args.action=="usage":
            if args.demo or args.csv.name=="usage-demo.csv":
                print("Örnek veri / Sample data")
            print(display(result,args.lang))
        elif args.action=="analyze":
            print(describe(result, args.lang))
        elif args.action=="guard":
            print(f"{result['failures']}/{result['threshold']} · {result['message']}")
        elif args.action=="plan":
            print(result['text'])
        elif args.action=="context":
            print(result['text'] or "Eşleşme yok / No match.")
            print(f"files={result['files_scanned']} scanned_chars={result['chars_scanned']} "
                  f"excerpt_chars={len(result['text'])} truncated={result['truncated']}",file=sys.stderr)
        elif isinstance(result,list):
            for record in result:
                print(" · ".join(str(v) for v in record.values() if v!=""))
            if not result:
                print("Eşleşme yok / No match.")
        else:
            for key,value in result.items():
                print(f"{key} = {value}")
        if isinstance(result, dict) and result.get("blocked"):
            return 3
        return 0
    except (ValueError,OSError,sqlite3.Error,RuntimeError) as exc:
        print(f"Hata / Error · {exc}",file=sys.stderr)
        return 2
