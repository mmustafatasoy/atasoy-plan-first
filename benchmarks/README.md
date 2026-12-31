# How to read the 0.5.0 measurements

[Türkçe özet](#türkçe-özet) · [Offline report](../token-report.html) · [Experiment code](../tools/benchmark.py)

## Single-line source lookup

Each comparison contains 12 paired questions. The second comparison reuses the same questions. There are 48 recorded requests across both runs. Model output and counts came from local inference, including failures. `examples/usage-demo.csv` and `token-demo.html` are separate fictional fixtures.

| Strategy | Prompt tokens | Output tokens | Total | Median total | Correct | Failed case numbers |
|---|---:|---:|---:|---:|---:|---|
| Full source in either trial | 14,349 | 43 | 14,392 | 1,246.5 | 9/12 | 8, 11, 12 |
| Excerpt with neighbors | 3,250 | 59 | 3,309 | 269 | 8/12 | 2, 8, 11, 12 |
| Focused excerpt | 2,854 | 65 | 2,919 | 236 | 9/12 | 8, 11, 12 |

Reduction is `100 × (full total − excerpt total) / full total`, computed on all requests. The report also shows group medians. The short group increased from 915 to 1,007 tokens with focus and to 1,065 with neighbors. Group medians and aggregate changes answer different questions.

- [Focused CSV](focus/usage.csv) and [responses, counts and input digests](focus/traces.json)
- [Neighbor CSV](neighbor/usage.csv) and [responses, counts and input digests](neighbor/traces.json)
- [Exact sources](../planfirst/) and [additional rules](../AGENTS.md)

The harness passes the same system prompt and fact question to the model. The baseline includes the whole relevant Python file. The other arm includes all of AGENTS.md and the text returned by local literal search over that one file. Each user message has a SHA-256 recorded in its trace. Run the release tests to check the messages against the bundled sources. Changing these files can change the messages.

The harness resets the model between requests and alternates order by case. There is one sample per condition per comparison. The result must match the requested value after trimming quote marks, outer whitespace and numeric separators for integer answers. Extra explanation counts as a miss even if it contains the value. The known file and literal are given to retrieval up front. There is no model-driven tool selection, multi-turn editing, API bill, inferred dollar saving or cache discount here. The first experiment motivated the focus option. Its second test uses the same questions, so it needs validation on new tasks.

## Reproduce with local weights

Use the unmodified 0.5.0 sources. Install the optional inference package in a separate environment. Obtain the [Qwen GGUF Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/blob/main/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf) separately and review its terms. The archive excludes weights. The runner requires SHA-256 `1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32`. Choose fresh output directories.

```bash
python3 -m pip install llama-cpp-python==0.3.38
python3 -m tools.benchmark /path/to/model.gguf --out trial-neighbor
python3 -m tools.benchmark /path/to/model.gguf --out trial-focus --focus
python3 -m planfirst usage --csv trial-focus/usage.csv --html local-results.html --lang en
```

The reference run used four CPU threads, context 6,144, seed 42, temperature 0 and at most 24 output tokens. Numerical backends and hardware can affect responses. For a real workflow compare all requests and successful tasks with the same model, tools, version and permissions. Keep raw private logs out of version control.

## Turkish guide search

| Release | First | Top three | No candidates |
|---|---:|---:|---:|
| 0.4.0 · 300 guides | 26/50 | 27/50 | 16/50 |
| 0.5.0 · 1,000 guides | 27/50 | 34/50 | 9/50 |

[The 50 questions](search-tr.json) were written internally from guide titles and IDs after tuning. Ten topics per original pack were sampled using seed 5050, excluding earlier evaluation topics. The authors had worked on the project. This is a small internal sample of old topics, with one expected ID per question. Other relevant results can count as misses. The releases have different catalogs as well as different ranking logic. The figures do not isolate the effect of normalization or assess the 700 new topics.

Run `python3 -m tools.evaluate_search --verbose` from the project root to compare current rankings with both snapshots. To verify the older snapshot, run the following from the clean 0.4.0 project root, giving the path to the 0.5.0 question file.

```bash
python3 - /path/to/0.5.0/benchmarks/search-tr.json <<'PY'
import json, sys
from planfirst.plans import match
with open(sys.argv[1], encoding="utf-8") as f:
    for row in json.load(f):
        assert [g["id"] for g in match(row["query"], 3)] == row["release_040"]
PY
```

The [earlier 70 questions](search-development.json), [legacy sample](../examples/search-sample.json), catalog phrases and per-guide fixtures helped develop or check the system. They are excluded from the comparison above.

## Türkçe özet

Aynı modelde bilinen dosya ve ifadeyle 12 kısa bilgi sorusunu iki kez karşılaştırdık. Tam dosya 14.392 token kullandı. Komşu satırlar eklenince 3.309 token harcandı ve doğru sayısı 9’dan 8’e düştü. Yalnız eşleşen satırlarda 2.919 tokenla 9 yanıt doğruydu. Bu son koşulda toplam azalma %79,72 oldu. Dört kısa dosya sorusunda tüketim 915’ten 1.007’ye çıktı. Gerçek projede dosyayı bulma, araç çağrıları ve yeniden denemeler de hesaba katılmalı.

Türkçe arama denemesinde eski beş paketten onar konu seçildi. İçeride hazırlanan 50 soruda ilk sonuç 27 kez, ilk üç sonuç 34 kez doğru rehberi içerdi. Dokuz soruda aday çıkmadı. Yeni 700 rehberin her birine ayrı işlev testi uygulandı. Bu testler doğal kullanıcı sorularındaki başarı oranını ölçmez.
