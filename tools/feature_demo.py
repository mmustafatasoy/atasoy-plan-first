"""Generate a repeatable example with the same code used by the CLI and MCP."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from planfirst.guard import retry_guard
from planfirst.workflow import project_report, project_plan


def example():
    with TemporaryDirectory() as tmp:
        state = Path(tmp) / "state"
        root = Path(tmp) / "app"
        root.mkdir()
        (root / "pyproject.toml").write_text(
            '[project]\nname="demo"\nversion="1.0"\ndependencies=["fastapi", "pytest"]\n')
        (root / "test_app.py").write_text('def test_example():\n    assert True\n')
        (root / "page.ts").write_text('export const title = "demo"\n')
        file = root / "package.json"
        file.write_text('{"dependencies":{"react":"18"}}')
        steps = []
        for stage in ("cold","warm","edit"):
            if stage=="edit":
                file.write_text('{"dependencies":{"vue":"3"}}')
            result = project_report(root,state)
            steps.append({"stage":stage, "stack":result["frameworks"],
                          "hits":result["cache"]["hits"], "misses":result["cache"]["misses"]})
        for pid in [512,786]:
            result = retry_guard(root,state,"unit","fail",f"ModuleNotFoundError demo pid={pid}")
            steps.append({"stage":"failed", "blocked":result["blocked"],"failures":result["failures"]})
        for tag in ("","changed imports"):
            plan=project_plan("python import error","en",root,action="unit",state_dir=state,evidence=tag)
            steps.append({"stage":"retry" if not tag else "changed",
                          "blocked":plan["blocked"],"failures":plan["failures"]})
        return steps


if __name__ == "__main__":
    print(json.dumps(example(),indent=2))
