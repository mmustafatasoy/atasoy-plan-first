"""Assemble an offline GitHub Pages preview from local, versioned artifacts."""
from pathlib import Path
import json
from planfirst.usage import load_usage
from tools.build_demo import inline_json

ROOT=Path(__file__).resolve().parents[1]


def token_page():
    focus,neighbor=[load_usage(ROOT/"benchmarks"/mode/"usage.csv") for mode in ("focus","neighbor")]
    template=(ROOT/"planfirst/dashboard.html").read_text("utf-8")
    template=template.replace("__DEMO__","false").replace("__GROUPS__",inline_json(focus))
    block="""<section id="trials" aria-label="Benchmark">
    <button id="focus" aria-pressed="true">--focus</button><button id="neighbors" aria-pressed="false"></button>
    <p id="method"></p></section>
    <div id="experiment" role="status"></div>"""
    css="""#trials{margin:17px 0}#trials button[aria-pressed=true]{background:#184c3b;color:#fff}
    #method{font-size:.92rem;max-width:85ch;width:100%}
    #experiment{padding:20px;background:#173c32;color:#fff;border-radius:16px;margin:16px 0}
    #experiment strong{font-size:clamp(1.5rem,4vw,2.24rem);color:#c9f3a3;letter-spacing:-.045em}
    #experiment p{color:#f7f5eb;max-width:88ch;margin-top:10px;font-size:.96rem}
    
    @media(max-width:450px){.legend{flex-wrap:wrap}h2{font-size:1.15rem}}"""
    script="""const compared=__NEIGHBORS__;
let compact=true;
function selectMode(useFocus){
 compact=useFocus;groups=compact?initial:compared;el('models').value='';draw();
}
el('focus').onclick=()=>selectMode(true);
el('neighbors').onclick=()=>selectMode(false);
function drawBenchmark(){
 el('trials').hidden=imported;el('experiment').hidden=imported;
 if(imported)return;
 put('mode',t('Yerel model ölçümü · Qwen2.5-Coder 0.5B Instruct · Q4_K_M','Local model run · Qwen2.5-Coder 0.5B Instruct · Q4_K_M'));
 put('focus',t('Tek satır','Matched line'));
 put('neighbors',t('Komşu satırlarla','With neighbors'));
 el('focus').setAttribute('aria-pressed',compact);el('neighbors').setAttribute('aria-pressed',!compact);
 put('method',t('Aynı 12 soru için tam Python dosyasını ve Plan First kesitini karşılaştır. İki deney aynı soruları tekrar kullanır. Her koşulda giriş ve üretilen yanıt sayıldı.','Compare one full Python file with the selected excerpt. Both experiments reuse the same 12 questions. Counts include input and generated output.'));
 const total=(mode,key)=>groups.reduce((v,g)=>v+g[mode][key],0);
 const a=total('baseline','total'),b=total('planfirst','total');
 const panel=el('experiment');panel.replaceChildren();
 add(panel,'strong','',fmt(a)+' → '+fmt(b)+' token');
 add(panel,'p','',t('Toplam azalma %','Total reduction ')+fmt((a-b)/a*100)+(tr?'':'%')+'  ·  '+t('Doğru ','Correct ')+total('baseline','wins')+'/12 → '+total('planfirst','wins')+'/12');
 add(panel,'p','',t('Dört kısa dosya sorusunda toplam tüketim 915’ten '+(compact?'1.007':'1.065')+' tokena çıktı. Bu sonuçlar tek satırlık bilgi bulma görevlerine ait. Diğer modeller ve kod yazma işleri ayrıca ölçülmeli.','On the four short-file questions the total rose from 915 to '+(compact?'1,007':'1,065')+' tokens. This measures single-line lookups. Other models and implementation tasks need separate tests.'));
}
""".replace("__NEIGHBORS__",inline_json(neighbor))
    template=template.replace("</style>",css+"</style>").replace('<div class="tools">',block+'<div class="tools">')
    template=template.replace("function draw(){",script+"function draw(){")
    template=template.replace(" const selected=el('models')"," drawBenchmark();\n const selected=el('models')")
    template=template.replace('()=>{groups=initial;isDemo=sample;', '()=>{compact=true;groups=initial;isDemo=sample;')
    return template


def main():
    report=token_page()
    (ROOT/'token-report.html').write_text(report,encoding='utf-8')
    pages={"guide":(ROOT/"demo.html").read_text("utf-8"),"tokens":report}
    for key in ("studio","orchard"):
        pages[key]=(ROOT/"planfirst/starters"/key/"index.html").read_text("utf-8")
    template=(ROOT/"tools/home.template.html").read_text("utf-8")
    (ROOT/"docs").mkdir(exist_ok=True)
    (ROOT/"docs/index.html").write_text(template.replace("__PAGES__",inline_json(pages)),encoding="utf-8")


if __name__=="__main__":
    main()
