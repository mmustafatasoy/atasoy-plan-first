"""Bounded, offline differential diagnosis. Never persist or echo the input log."""
import re
from .plans import guides, match

FACTS = {
    **dict.fromkeys(("bytes_free", "inodes_free", "min_sdk", "device_api",
                     "required_java", "actual_java", "installed_code", "new_code"), int),
    **dict.fromkeys(("same_environment", "module_visible", "port_occupied",
                     "lock_held", "mount_read_only", "oom_recorded"), bool),
}

# The first matching line for each signal is the evidence pointer.
SIGNALS = {
    "disk-space": (r"\benospc\b|no space left on device|errno 28\b",
                   "Yazma için alan, inode veya kota yetersiz olabilir.",
                   "A write may be limited by space, inodes or quota."),
    "python-import": (r"\bmodulenotfounderror\b|no module named\b",
                      "Çalışan yorumlayıcı modüle erişemiyor olabilir.",
                      "The running interpreter may lack access to the module."),
    "port-conflict": (r"\beaddrinuse\b|address already in use",
                      "Aynı adres ve portta bir dinleyici olabilir.",
                      "A listener may already be bound to that address and port."),
    "apt-lock": (r"could not get lock .{0,80}(?:apt|dpkg)|unable to acquire the dpkg frontend lock",
                 "Başka bir paket işlemi kilidi tutuyor olabilir.",
                 "Another package job may hold the lock."),
    "gradle-jdk": (r"android gradle plugin requires java|gradle requires jvm|gradle requires java",
                   "Derleme JVM sürümü yetersiz olabilir.",
                   "The build may be running on an older JVM than required."),
    "apk-minsdk": (r"\binstall_failed_older_sdk\b|requires newer sdk version",
                   "APK cihazın desteklediğinden daha yüksek bir API düzeyi isteyebilir.",
                   "The APK may require a newer device API level."),
    "apk-downgrade": (r"\binstall_failed_version_downgrade\b|version downgrade detected",
                      "Kurulmak istenen paketin sürüm kodu düşük olabilir.",
                      "The incoming package may have a lower version code."),
    "node-engine": (r"\bebadengine\b|unsupported engine for",
                   "Node sürümü paket aralığıyla uyuşmayabilir. Uyarı tek başına durma nedeni sayılmaz.",
                   "Node may be outside the package range. This warning alone may not explain a failure."),
    "memory": (r"\boomkilled\b|out of memory: killed process|\boom killer\b",
               "İşlem bellek sınırı nedeniyle sonlandırılmış olabilir.",
               "The process may have hit a memory limit."),
    "mount-readonly": (r"\berofs\b|read-only file system",
                       "İlgili bağlama noktası yazmayı engelliyor olabilir.",
                       "The relevant mount may prevent writes."),
    "permissions": (r"\beacces\b|permission denied|errno 13\b",
                    "İşlem hedef dosyaya veya üst dizine erişemiyor olabilir.",
                    "The caller may lack access to a file or parent directory."),
    "dns": (r"\beai_again\b|temporary failure in name resolution|\bnxdomain\b|\bservfail\b",
            "Ad çözümleme başarısız görünüyor. Sorun kaynağını ayrıca doğrula.",
            "Name resolution appears to have failed. Its underlying cause is still open."),
    "python-tabs": (r"taberror:|inconsistent use of tabs and spaces",
                    "Girintideki sekmeler ve boşluklar aynı bloğu farklı yorumlatabilir.",
                    "Mixed indentation may change how a block is parsed."),
    "sqlite-health": (r"database disk image is malformed|\bsqlite_corrupt\b",
                      "Veritabanında yapısal tutarsızlık olabilir. Özgün dosyayı koru.",
                      "Storage may be inconsistent. Preserve the original file."),
    "docker-arch": (r"exec format error",
                    "İkili dosyanın mimarisi veya giriş betiği uyumsuz olabilir. Önce ortamı doğrula.",
                    "Check executable architecture and entry script format. Confirm whether a container is involved."),
}
PATTERNS = {k: re.compile(v[0], re.I) for k,v in SIGNALS.items()}
PAIRS = {"apk-minsdk": ("device_api", "min_sdk"),
         "gradle-jdk": ("actual_java", "required_java"),
         "apk-downgrade": ("new_code", "installed_code")}
BOOLS = {"port-conflict":"port_occupied", "apt-lock":"lock_held",
         "mount-readonly":"mount_read_only", "memory":"oom_recorded"}
ORDER = {"supported":0,"hypothesis":1,"conflict":2,"guide_only":3}


def _weigh(key, facts, tr):
    hypothesis = SIGNALS[key][1 if tr else 2]
    status = "hypothesis"
    used = {}
    if key == "disk-space":
        used = {k:facts[k] for k in ("bytes_free","inodes_free") if k in facts}
        if used.get("bytes_free") == 0:
            status = "supported"
            hypothesis = ("Yeni veri için boş bayt kalmamış." if tr
                          else "The reported available byte count is zero.")
        elif used.get("inodes_free") == 0 and used.get("bytes_free",0)>0:
            key, status = "inodes", "supported"
            hypothesis = ("Bayt var ancak boş inode görünmüyor. Sabit inode sınırını doğrula." if tr
                          else "Free bytes remain but no free inodes are reported. Verify inode accounting.")
        elif len(used)==2 and min(used.values())>0:
            status = "conflict"
            hypothesis = ("Ölçüm anında alan tamamen tükenmemiş. Kotayı, hedefi ve yazma boyutunu karşılaştır." if tr
                          else "Some capacity remained at measurement time. Check quota, target and write size.")
    elif key == "python-import":
        used = {k:facts[k] for k in ("same_environment","module_visible") if k in facts}
        if used.get("module_visible") is True:
            status = "conflict"
            hypothesis = ("Modül şimdi görünür. Hata anındaki yorumlayıcıyı ve modül adını doğrula." if tr
                          else "The module is visible now. Check the failing interpreter and exact import name.")
        elif used.get("same_environment") is False:
            status = "supported"
            hypothesis = ("Kurulum ve çalışma ortamları farklı. Modülün hedef ortamda olduğunu doğrula." if tr
                          else "Install and runtime environments differ. Verify the module in the target environment.")
        elif used.get("module_visible") is False:
            status = "supported"
    elif key in PAIRS:
        a,b = PAIRS[key]
        if a in facts and b in facts:
            used = {a:facts[a],b:facts[b]}
            status = "supported" if facts[a]<facts[b] else "conflict"
    elif key in BOOLS and BOOLS[key] in facts:
        used = {BOOLS[key]:facts[BOOLS[key]]}
        status = "supported" if facts[BOOLS[key]] else "conflict"
    if status == "conflict" and key not in ("disk-space","python-import"):
        hypothesis = ("Ölçümler ilk varsayımı desteklemiyor. Aynı işlem ve sürümde yeniden ölç." if tr else
                      "Measurements conflict with the initial hypothesis. Recheck the same operation and version.")
    return key,status,hypothesis,used


def diagnose(error: str, facts: dict | None = None, lang: str = "tr") -> dict:
    if not isinstance(error,str) or not error.strip() or len(error)>16384 or lang not in ("tr","en"):
        raise ValueError("1–16384 karakter / Use a short error in tr or en.")
    if facts is None:
        facts = {}
    if not isinstance(facts,dict) or any(
        k not in FACTS or type(v) is not FACTS[k] or
        (type(v) is int and not 0 <= v <= 2**63-1) for k,v in facts.items()
    ):
        raise ValueError("Geçersiz ölçüm / Invalid diagnostic fact.")
    tr = lang == "tr"
    evidence = {}
    for line_no, line in enumerate(error.splitlines(),1):
        for key, pattern in PATTERNS.items():
            if key not in evidence and pattern.search(line):
                evidence[key] = (line_no,line[:512])
    items = []
    for key,(number,context) in evidence.items():
        item_id,status,hypothesis,used = _weigh(key,facts,tr)
        if key in ("permissions","docker-arch") and context.strip():
            specific=match(context)
            if specific and specific[0]["id"] in {"ci-executable","noexec-mount","android-usb","cpu-architecture"}:
                item_id=specific[0]["id"]
                hypothesis=("Özel bir bağlam eşleşti. Kontrolü ilgili ortamda doğrula." if tr else
                            "A more specific context matched. Confirm it in the affected environment.")
        items.append({"id":item_id,"line":number,"status":status,
                      "hypothesis":hypothesis,"facts":used})
    if not items:
        # A broad match can suggest a check but cannot establish causality.
        for number,line in enumerate(error.splitlines()[:40],1):
            result = match(line[:512]) if line.strip() and line[:512].strip() else []
            if result:
                items.append({"id":result[0]["id"],"line":number,"status":"guide_only",
                              "hypothesis":("Yalnızca konu eşleşti. Nedeni belirlemek için ölçüm gerekli."
                                            if tr else "Topic match only. Collect evidence before inferring a cause."),
                              "facts":{}})
                break
    if not items:
        return {"primary":None,"others":[],"message":(
            "Yeterli kanıt yok. İlk hata satırı ve sürümle yeniden dene." if tr
            else "Insufficient evidence. Try the first error line and version.")}
    items.sort(key=lambda i:(ORDER[i["status"]],i["line"]))
    first = items[0]
    record = next(g for g in guides() if g["id"]==first["id"])
    first.update(title=record["title_"+lang],check=record["check_"+lang],commands=record["commands"],
                 verify=record["verify_"+lang],source=record["url"])
    return {"primary":first,"others":items[1:4],"signal_count":len(items)}


def render(result, lang="tr"):
    item = result["primary"]
    if item is None:
        return result["message"]
    tr = lang=="tr"
    labels = {"supported":"Ölçümle destekleniyor","conflict":"Çelişki","hypothesis":"Olası neden",
              "guide_only":"Rehber eşleşmesi"}
    status = labels[item["status"]] if tr else item["status"]
    rows = [f"{item['title']} · {status} · {'satır' if tr else 'line'} {item['line']}",
            item["hypothesis"]]
    if item["facts"]:
        rows.append(" · ".join(f"{k}={v}" for k,v in item["facts"].items()))
    rows.extend([item["check"],*item["commands"],
                 ("Doğrulama · " if tr else "Verification · ")+item["verify"], item["source"]])
    for alt in result["others"]:
        rows.append(f"+ {alt['id']} ({alt['line']}) · {alt['hypothesis']}")
    return "\n".join(rows)
