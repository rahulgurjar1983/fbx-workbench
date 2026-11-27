import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECK = HERE / "ci_jobs.py"
PIN = "fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09"

GOOD = f"""
on: pull_request
jobs:
  check:
    runs-on: [self-hosted, dl380]
    steps:
      - uses: actions/checkout@{PIN}
      - run: true
"""

PLANTS = {
    "a hosted runner": GOOD.replace("[self-hosted, dl380]", "ubuntu-24.04"),
    "the fleet without its label": GOOD.replace("[self-hosted, dl380]", "[self-hosted]"),
    "no runs-on": GOOD.replace("    runs-on: [self-hosted, dl380]\n", ""),
    "the m93p label": GOOD.replace("[self-hosted, dl380]", "[self-hosted, fbx-workbench]"),
    "setup-python": GOOD + f"      - uses: actions/setup-python@{PIN}\n",
    "setup-go": GOOD + f"      - uses: actions/setup-go@{PIN}\n",
    "actions/cache": GOOD + f"      - uses: actions/cache@{PIN}\n",
    "actions/cache/restore": GOOD + f"      - uses: actions/cache/restore@{PIN}\n",
    "Swatinem/rust-cache": GOOD + f"      - uses: Swatinem/rust-cache@{PIN}\n",
    "an action pinned to a tag": GOOD.replace(f"@{PIN}", "@v6"),
    "a second job on a hosted runner": GOOD + "  smoke:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: true\n",
    "no jobs": "on: pull_request\n",
    "setup-python in other case": GOOD + f"      - uses: actions/Setup-Python@{PIN}\n",
    "rust-cache in other case": GOOD + f"      - uses: swatinem/rust-cache@{PIN}\n",
    "another cache action": GOOD + f"      - uses: mozilla-actions/sccache-action@{PIN}\n",
    "a docker image by tag": GOOD + "      - uses: docker://alpine:3.20\n",
    "a service image by tag": GOOD.replace("    steps:\n", "    services:\n      postgres:\n        image: postgres:17.6\n    steps:\n"),
    "a service with no image": GOOD.replace("    steps:\n", "    services:\n      postgres:\n        env: {}\n    steps:\n"),
    "a job container by tag": GOOD.replace("    steps:\n", "    container: alpine:3.20\n    steps:\n"),
    "a job container mapping by tag": GOOD.replace("    steps:\n", "    container:\n      image: alpine:3.20\n    steps:\n"),
}

COMPOSITE_GOOD = f"""
runs:
  using: composite
  steps:
    - uses: actions/checkout@{PIN}
"""

COMPOSITE_PLANTS = {
    "a composite action using setup-python": COMPOSITE_GOOD + f"    - uses: actions/setup-python@{PIN}\n",
    "a composite action using a cache": COMPOSITE_GOOD + f"    - uses: actions/cache@{PIN}\n",
    "a docker action by tag": "runs:\n  using: docker\n  image: docker://alpine:3.20\n",
    "a docker action built from a Dockerfile": "runs:\n  using: docker\n  image: Dockerfile\n",
}


def run_tree(workflow, composite, yaml_suffix, tmp):
    root = Path(tmp) / "tree"
    if root.exists():
        import shutil
        shutil.rmtree(root)
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".github" / "workflows" / f"ci.{yaml_suffix}").write_text(workflow)
    if composite is not None:
        (root / ".github" / "actions" / "tools").mkdir(parents=True)
        (root / ".github" / "actions" / "tools" / "action.yml").write_text(composite)
    return subprocess.run([sys.executable, "-I", str(CHECK), "--root", str(root)], capture_output=True, text=True)


def run_tree_with(workflow, actions, tmp):
    root = Path(tmp) / "tree-with"
    if root.exists():
        import shutil
        shutil.rmtree(root)
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".github" / "workflows" / "ci.yml").write_text(workflow)
    for where, text in actions.items():
        (root / where).mkdir(parents=True)
        (root / where / "action.yml").write_text(text)
    return subprocess.run([sys.executable, "-I", str(CHECK), "--root", str(root)], capture_output=True, text=True)


ELSEWHERE = {
    "a local action outside .github/actions using setup-python": (
        "      - uses: ./tools/x\n",
        {"tools/x": COMPOSITE_GOOD + f"    - uses: actions/setup-python@{PIN}\n"},
    ),
    "a local Docker action outside .github/actions by tag": (
        "      - uses: ./tools/x\n",
        {"tools/x": "runs:\n  using: docker\n  image: docker://alpine:3.20\n"},
    ),
    "a local action that is not there": ("      - uses: ./tools/missing\n", {}),
}


def run(text, tmp, name):
    path = Path(tmp) / f"{name}.yml"
    path.write_text(text)
    return subprocess.run([sys.executable, "-I", str(CHECK), str(path)], capture_output=True, text=True)


def main():
    fails = 0
    with tempfile.TemporaryDirectory() as tmp:
        good = run(GOOD, tmp, "good")
        if good.returncode != 0:
            fails += 1
            print(f"FAIL a fleet workflow is refused: {good.stdout}{good.stderr}")
        for i, (what, text) in enumerate(PLANTS.items()):
            r = run(text, tmp, f"plant{i}")
            if r.returncode == 0:
                fails += 1
                print(f"FAIL {what} is taken")
        pinned = "alpine@sha256:" + "a" * 64
        good_tree = run_tree(
            GOOD.replace("    steps:\n", f"    container: {pinned}\n    services:\n      postgres:\n        image: postgres:17.6@sha256:{'b' * 64}\n    steps:\n")
            + f"      - uses: docker://{pinned}\n      - uses: ./.github/actions/tools\n",
            COMPOSITE_GOOD,
            "yml",
            tmp,
        )
        if good_tree.returncode != 0:
            fails += 1
            print(f"FAIL a fleet tree with pinned images and a clean composite action is refused: {good_tree.stdout}{good_tree.stderr}")
        for what, (step, actions) in ELSEWHERE.items():
            r = run_tree_with(GOOD + step, actions, tmp)
            if r.returncode == 0:
                fails += 1
                print(f"FAIL {what} is taken")
        clean = run_tree_with(GOOD + "      - uses: ./tools/x\n", {"tools/x": COMPOSITE_GOOD}, tmp)
        if clean.returncode != 0:
            fails += 1
            print(f"FAIL a clean local action outside .github/actions is refused: {clean.stdout}{clean.stderr}")
        hidden = run_tree(GOOD.replace("[self-hosted, dl380]", "ubuntu-24.04"), None, "yaml", tmp)
        if hidden.returncode == 0:
            fails += 1
            print("FAIL a hosted job in a .yaml workflow is taken")
        for what, text in COMPOSITE_PLANTS.items():
            r = run_tree(GOOD, text, "yml", tmp)
            if r.returncode == 0:
                fails += 1
                print(f"FAIL {what} is taken")
    if fails:
        sys.exit(f"{fails} failed")
    total = len(PLANTS) + len(COMPOSITE_PLANTS) + len(ELSEWHERE) + 1
    print(f"PASS: the CI job check refuses {total} planted workflows and actions and passes three fleet trees")


if __name__ == "__main__":
    main()
