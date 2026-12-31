"""Read a minimal operator-supplied HTTPS configuration summary. No client or network."""
import json
from pathlib import Path
import re
from .policy import HEADERS, extras, session_fields

NAMES = ("X-Content-Type-Options", "Content-Security-Policy", "Strict-Transport-Security",
         "Referrer-Policy")
DOCS = "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/"
HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
ALLOWED = {h.lower() for h in NAMES} | {"content-security-policy-report-only"} | HEADERS


def _host(raw):
    if not isinstance(raw,str):
        raise ValueError("Alan adı gerekli / Domain required.")
    name = raw.lower()
    parts = name.split(".")
    if (len(name)>253 or len(parts)<2 or parts[-1].isdigit()
            or not raw.isascii() or not all(HOST.fullmatch(part) for part in parts)):
        raise ValueError("Tam alan adı gerekli / Use an exact ASCII hostname.")
    return name


def _fields(pairs):
    obj = {}
    for key,value in pairs:
        key = key.lower()
        if key in obj:
            raise ValueError("Yinelenen alan / Duplicate field.")
        obj[key] = value
    return obj


def review(owned_domain: str, path: Path, lang: str="tr") -> dict:
    """Only compare an exact declared hostname with a sanitized local JSON summary."""
    expected = _host(owned_domain)
    if lang not in ("tr","en") or path.is_symlink() or not path.is_file():
        raise ValueError("Yerel JSON dosyası seç / Select a local JSON file.")
    with path.open("rb") as handle:
        raw = handle.read(32769)
    if len(raw)>32768:
        raise ValueError("Dosya sınırı / File limit 32 KiB.")
    try:
        data = json.loads(raw.decode("utf-8-sig"),object_pairs_hook=_fields)
    except (RecursionError,UnicodeError,json.JSONDecodeError) as exc:
        raise ValueError("JSON biçimini kontrol et / Check JSON format.") from exc
    if (not isinstance(data,dict) or set(data)-{"session_attributes"}!={"domain","https_headers"}
            or _host(data["domain"])!=expected):
        raise ValueError("Alan adı veya şema eşleşmedi / Exact domain or schema mismatch.")
    headers=data["https_headers"]
    if (not isinstance(headers,dict) or set(headers)-ALLOWED or any(
            not isinstance(v,str) or not v.isprintable() or len(v)>8192 for v in headers.values())):
        raise ValueError("Yalnızca izinli başlıkları ekle / Include only supported headers.")
    cookie=session_fields(data.get("session_attributes",{}))
    tr=lang=="tr"
    def t(a,b):
        return a if tr else b
    rows=[]
    def row(index,status,action):
        rows.append(dict(header=NAMES[index],status=status,check=action,source=DOCS+NAMES[index]))
    mime,csp,hsts,ref=[headers.get(name.lower(),"").strip() for name in NAMES]
    status = "nosniff" if mime.lower()=="nosniff" else ("review" if mime else "absent")
    row(0,status,t("Betik ve CSS türlerini doğrula. Test ortamında nosniff ile yüklemeyi dene.",
                   "Check script and CSS MIME types. Test loading with nosniff in staging."))
    status="present" if csp else ("report_only" if headers.get("content-security-policy-report-only","").strip() else "absent")
    row(1,status,t("İzin verilen kaynakları gözden geçir. Raporlama tek başına kuralları uygulamaz. Politikanın içeriği değerlendirilmedi.",
                   "Review allowed sources. Reporting alone does not enforce a policy. Policy contents were not assessed."))
    ages=[part.strip() for part in hsts.lower().split(";") if part.strip().startswith("max-age")]
    age = re.fullmatch(r'max-age\s*=\s*([0-9]{1,18})',ages[0]) if len(ages)==1 else None
    status = ("max_age_positive" if int(age[1]) else "max_age_zero") if age else ("review" if hsts else "absent")
    row(2,status,t("Kalıcı HTTPS erişimini ve sertifika yenilemeyi doğrula. Tüm alt alanlar hazır olmadan kapsamı genişletme.",
                   "Verify reliable HTTPS and certificate renewal. Check every subdomain before extending coverage."))
    status = "review" if ref.lower().split(",")[-1].strip()=="unsafe-url" else ("present" if ref else "absent")
    row(3,status,t("Siteler arası gezinmede aktarılan adres bilgisini test et. Tarayıcı varsayılanlarını dikkate al.",
                   "Check referral details passed across sites. Account for browser defaults."))
    return {"domain":expected,"scope":"offline_configuration","ownership_verified":False,
            "notice":t("Yalnızca verilen ayarlar incelendi. Alan adı sahipliği doğrulanmadı. Eksik kayıt tek başına açık göstermez.",
                       "Supplied settings only. Ownership was not verified. Missing entries alone do not establish a vulnerability."),
            "checks":rows,"additional":extras(headers,cookie,lang)}


def describe_review(report,lang="tr"):
    labels={"absent":"Kayda eklenmemiş","present":"Kayıtta var","review":"Gözden geçir",
            "report_only":"Yalnızca raporlama","max_age_zero":"Süre sıfır",
            "max_age_positive":"Pozitif süre","nosniff":"nosniff"}
    labels.update(unknown="Bilgi yok",observed="Ölçüt gözlendi",review="İncele")
    lines=[report["domain"],report["notice"]]
    lines.append("Gözlenen ölçütler güvenlik garantisi sunmaz." if lang=="tr" else "Observed checks do not certify security.")
    for item in report["checks"]+report.get("additional",[]):
        status=item["status"]
        lines += ["",item["header"]+" · "+(labels[status] if lang=="tr" else status),
                  item["check"],item["source"]]
    return "\n".join(lines)
