# Atasoy Plan First

**Give your coding assistant the next useful check before it edits a file.** Search 1,000 guides offline, inspect a project and send only the lines that help answer the question.

[**Türkçe**](README.tr.md) · [**Live demo**](https://mmustafatasoy.github.io/atasoy-plan-first/) · [Download ZIP](https://github.com/mmustafatasoy/atasoy-plan-first/archive/refs/heads/main.zip) · [Manual](MANUAL.md) · [Measurements](benchmarks/README.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

### Why can a disk with free space refuse a new file?

Open [the offline page](docs/index.html) from the extracted archive. Try the four readings for the same error. The example shows when to check free blocks, when to inspect inodes and when the available evidence is inconclusive.

![A search for No space left on device returns two guides and checks for disk space and free inodes.](docs/guide-en.png)

## Start in the terminal

Version 0.5.0 uses Python 3.10+ and the standard library. Run these from a trusted copy of this repository. No API key or model download is needed.

```bash
python3 -m planfirst plan "No space left on device" --lang en
python3 -m planfirst analyze --root . --lang en
python3 -m planfirst context "MAX_NOTES =" --root planfirst --focus
```

The last command finds `MAX_NOTES = 256` and gives its file and line number. Omit `--focus` to include neighboring lines. Read the surrounding code before changing behavior.

| Need | Where to start |
|---|---|
| Connect a coding assistant | Review [AGENTS.md](AGENTS.md), [client adapters](adapters/) or the [optional MCP server](MANUAL.md#install-the-optional-mcp-server). |
| Debug a recurring failure | [Analyze manifests and check retry history](MANUAL.md#project-analysis-and-caching). Record actual failures before retrying. |
| Explore a design | Run `python3 -m planfirst brief game android --lang en` for a design decision and acceptance checks. |
| Review a site's HTTPS settings | Run `python3 -m planfirst defense --owned-domain shop.example.com --settings examples/https-expanded.json --lang en`. |

The CLI compares a declared hostname with a local settings summary. Its 13 observations cover selected header and session attributes. It never contacts a target or changes a server. Ownership is self-declared. Omit credentials, cookie values and identifying information. Review all findings in context.

## Try a starter

Each command creates a **new** folder. Open the first two `index.html` files locally, or import `orbit/project.godot` in Godot 4. Replace the sample portfolio address before sharing it.

```bash
python3 -m planfirst template studio --out site
python3 -m planfirst template orchard --out orchard
python3 -m planfirst template godot --out orbit
```

## What we measured

We ran 12 single-line source lookups with local Qwen2.5-Coder 0.5B Instruct Q4_K_M. Both excerpt modes include the full project instructions. The file and search term were known in advance.

| Input strategy | Prompt + completion tokens | Correct |
|---|---:|---:|
| Full source file | 14,392 | 9/12 |
| Matching lines and neighbors | 3,309 | 8/12 |
| Matching lines only | 2,919 | 9/12 |

In this trial `--focus` reduced total tokens by **79.72%**. The four short-file cases went the other way, from 915 to 1,007 tokens. These are single-turn lookups on one model. Real coding sessions add exploration, calls and retries. [Inspect both trials](token-report.html) or [review the prompts, scores and caveats](benchmarks/README.md).

In a separate internal set of 50 Turkish questions the target appeared in the first three results 34 times in 0.5.0 and 27 times in 0.4.0. First-place hits went from 26 to 27. See [all rankings, including misses](benchmarks/search-tr.json).

## Improve a guide

If a check saved you time, a voluntary GitHub star helps others find the project. A useful contribution is a short sanitized question, the guide you expected and what you observed. [How to contribute](CONTRIBUTING.md).
