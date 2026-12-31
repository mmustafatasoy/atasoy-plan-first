"""Offline starter projects. Only an explicit CLI action creates a new folder."""
from pathlib import Path
import shutil
import os

ROOT=Path(__file__).with_name("starters")
TEMPLATES={
    "studio":(("index.html",),"Web portföyü","Web portfolio"),
    "orchard":(("index.html",),"Tarayıcıda meyve sepeti oyunu","Browser fruit catcher"),
    "godot":(("project.godot","main.tscn","main.gd","smoke.gd"),"Godot 4 yörünge oyunu","Godot 4 orbit game"),
}


def templates(lang="tr"):
    return [{"id":key,"title":value[1 if lang=="tr" else 2],"entry":value[0][0]}
            for key,value in TEMPLATES.items()]


def create(name: str, destination: Path):
    if name not in TEMPLATES:
        raise ValueError("Bilinmeyen şablon / Unknown template.")
    path=Path(os.path.abspath(destination.expanduser()))
    if path.parent.resolve()!=path.parent or not path.parent.is_dir():
        raise ValueError("Var olan doğrudan üst klasörü seç / Choose an existing parent without symlinks.")
    sources=[ROOT/name/f for f in TEMPLATES[name][0]]
    if not all(f.is_file() and not f.is_symlink() for f in sources):
        raise ValueError("Şablon eksik / Incomplete template.")
    path.mkdir(mode=0o755,exist_ok=False)
    created=[]
    try:
        for source in sources:
            target=path/source.name
            with source.open("rb") as src,target.open("xb") as dest:
                created.append(target)
                shutil.copyfileobj(src,dest)
    except OSError:
        for f in created:
            f.unlink(missing_ok=True)
        path.rmdir()
        raise
    return {"template":name,"entry":str(created[0]),"files":len(created)}
