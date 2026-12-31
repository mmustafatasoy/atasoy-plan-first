# Contribute a guide

Start with one reproducible symptom. Use a short public example with no credentials or personal logs. A contribution should help someone decide what to inspect next.

1. Pick the right file in `planfirst/data/`. Copy the shape of one entry. Use a unique lowercase slug, distinctive phrases in English and Turkish, short titles, one evidence check and one clear success condition in both languages.
2. Add a direct HTTPS reference to a primary source. Paraphrase in your own words. Say which versions and distributions you checked in the pull request.
3. Suggest one to three inspection commands. Exclude privilege escalation, writes, restarts, downloads and secret dumps. Use named placeholders. Guides are only text.
4. Exercise the guide with real examples that are absent from its terms. Include a nearby confusing symptom to test incorrect matches. Add a regression test in `tests/`.
5. Run `python3 -m unittest discover -s tests -v`, then `python3 -m tools.build_demo` and `python3 -m tools.release_pages`. Inspect the resulting diff. Refresh the counts in both README files if they changed.

The demo builder accepts an optional `--repo OWNER/REPOSITORY` after publication. It adds a plain GitHub link in the voluntary feedback message. Do not add automatic starring, popups, access gates, rewards for stars or telemetry.

## Scope

Expand Linux coverage with real examples from supported Ubuntu releases. Keep guides separate from package and manual title discovery. Do not duplicate entries to inflate coverage. Priorities include package recovery diagnosis, hardware support, containers and build tooling.

## Testing notes

In addition to a passing test suite, mention any commands you could not check. Confirm behavior with only basic CLI dependencies and with the optional MCP extra. Avoid performance estimates unless measurements, model revisions, success rates and the protocol are provided.

For a new guide, include a distinct realistic query in the matching file under `tests/*_examples.json`. Update the pack totals in the catalog and standalone demo tests, README files and demo introduction. Rebuild and run `node tools/check_demo.cjs`. Keep new examples free of real user data.

## Planning and measurement

Keep planning modules in `planfirst/data/briefs.json` declarative. Each module has a title, decision, acceptance check and two guide IDs. Put additional search phrases in `planfirst/data/search_terms.json` under an existing guide ID. Add multi-clause regressions in `tests/search_regressions.json`. Keep independent evaluation questions separate from development fixtures.

Run `node tools/check_dashboard.cjs` to check paired calculations and CSV handling. Always label sample data. Keep private reports and project notes outside version control. Only the bundled public benchmark files have an explicit CSV exception.

## Release validation

Run `python3 -m tools.evaluate_search --verbose` to inspect ranking changes. Preserve misses. The release tests check the benchmark prompts against the code and AGENTS.md. When changing these inputs, retain the 0.5.0 version for reference and create a separately labeled evaluation. Never carry old scores over to new prompts.

The core suite needs only Python. Install the MCP extra to run the two transport tests. Browser checks are optional and use Python Playwright with Chromium. Run `python3 -m tools.browser_smoke` from the project root, optionally setting `BROWSER_BIN` to a local Chromium executable. Checks open local files at 1280, 390 and 320 CSS pixels. Confirm the Godot starter separately using the command in [the manual](MANUAL.md).
