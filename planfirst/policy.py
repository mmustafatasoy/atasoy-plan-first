"""Local configuration checks on deliberately small, non-secret statements."""

MDN="https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/"
COOKIE=MDN+"Set-Cookie"
SESSION="https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html"
HEADERS={"permissions-policy","x-frame-options","cache-control"}
SCHEMA={"secure":bool,"http_only":bool,"same_site":str,"host_only":bool}


def session_fields(data):
    if not isinstance(data,dict) or set(data)-set(SCHEMA):
        raise ValueError("Çerez değeri ekleme / Use cookie attributes only.")
    for key,value in data.items():
        if type(value) is not SCHEMA[key]:
            raise ValueError("Çerez alan türü / Invalid attribute type.")
    if "same_site" in data and data["same_site"].lower() not in ("lax","strict","none","unset"):
        raise ValueError("SameSite · Lax, Strict, None, unset.")
    return data


def extras(headers,cookie,lang):
    """Observed means a narrow check matched. It never certifies a policy."""
    checks=[]
    def add(name,result,tr,en,url):
        state="unknown" if result is None else ("observed" if result else "review")
        checks.append({"header":name,"status":state,"check":tr if lang=="tr" else en,"source":url})
    enforced=headers.get("content-security-policy","").strip().lower()
    directives={}
    for section in enforced.split(";"):
        fields=section.split()
        if fields:
            directives.setdefault(fields[0],fields[1:])
    frames=directives.get("frame-ancestors",[])
    xfo=headers.get("x-frame-options","").strip().upper()
    frame_ok=frames in (["'self'"],["'none'"]) if "frame-ancestors" in directives else xfo in ("DENY","SAMEORIGIN")
    add("Framing",frame_ok if enforced or xfo else None,
        "Sayfayı kimlerin çerçeveye alabileceğini belirle. frame-ancestors için default-src devralınmaz. Harici izinleri elle denetle.",
        "Check who may embed this page. frame-ancestors does not inherit default-src. Review any external allowlist manually.",
        MDN+"Content-Security-Policy/frame-ancestors")
    scripts=directives.get("script-src",directives.get("default-src",[]))
    add("CSP script sources",bool(scripts) and not set(scripts)&{"*","'unsafe-eval'","'unsafe-inline'","http:"} if enforced else None,
        "Betik kaynaklarını, jokerleri ve satır içi kuralları test ortamında gözden geçir. Bu basit kontrol nonce ve karma önceliğini çözümlemez.",
        "Review script sources, wildcards and inline allowances in staging. This check does not resolve nonce or hash precedence.",
        MDN+"Content-Security-Policy/script-src")
    add("CSP object-src",directives.get("object-src",directives.get("default-src"))==["'none'"] if enforced else None,
        "Gömülü nesne gerekmiyorsa object-src için 'none' seçeneğini test et.",
        "If no embedded objects are required, test object-src with 'none'.",MDN+"Content-Security-Policy/object-src")
    pp=headers.get("permissions-policy","").strip().lower()
    chosen={part.split("=",1)[0].strip() for part in pp.split(",") if "=" in part}
    add("Permissions-Policy",{"camera","microphone","geolocation"}<=chosen if pp else None,
        "Kamera, mikrofon ve konum izinlerini işlevlerle karşılaştır. Yalnızca adların varlığı denetlenir.",
        "Review camera, microphone and location needs. Only the presence of names is checked.",MDN+"Permissions-Policy")
    cache=headers.get("cache-control","").strip().lower()
    flags={s.strip().split("=",1)[0] for s in cache.split(",")}
    add("Cache-Control",bool(flags&{"no-store","private"}) and "public" not in flags if cache else None,
        "Kişisel içerikte ortak önbelleği ve depolama ihtiyacını incele. Herkese açık statik sayfalar farklı değerlendirilebilir.",
        "Review shared caching and storage for personalized responses. Public static pages can have different needs.",
        MDN+"Cache-Control")
    add("Session Secure",cookie.get("secure"),
        "Oturum çerezinin HTTPS ile sınırlı olduğunu doğrula.","Check that session cookies are limited to HTTPS.",COOKIE)
    add("Session HttpOnly",cookie.get("http_only"),
        "Oturum kimliğine istemci betiğinden erişilmediğini doğrula.","Check that scripts do not need access to the session ID.",SESSION)
    same=cookie.get("same_site","").lower()
    add("Session SameSite",same in ("strict","lax") if same else None,
        "Siteler arası giriş akışını dene. SameSite=None için Secure da gerekir.",
        "Test cross-site login. SameSite=None also requires Secure.",COOKIE)
    add("Session host scope",cookie.get("host_only"),
        "Çerezin alt alanlara paylaşılması gerekmiyorsa Domain alanını kaldırmayı test et.",
        "Test omitting Domain if no subdomain sharing is needed.",COOKIE)
    return checks
