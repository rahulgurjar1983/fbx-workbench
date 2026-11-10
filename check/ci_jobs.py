import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("FAIL: PyYAML is required (pip install PyYAML==6.0.3)")

ROOT = Path(__file__).resolve().parent.parent
FLEET = ["self-hosted", "fbx-workbench"]
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}")
LOCAL = {"root": ROOT, "seen": set()}


def step_problems(steps, where):
    found = []
    for step in steps or []:
        uses = step.get("uses") if isinstance(step, dict) else None
        if uses is None:
            continue
        uses = str(uses)
        if uses.startswith("./"):
            found += local_problems(uses, where)
            continue
        if uses.startswith("docker://"):
            if not DIGEST.search(uses):
                found.append(f"{where}: {uses} is not pinned to an image digest")
            continue
        action, _, ref = uses.partition("@")
        name = action.lower()
        if name.rsplit("/", 1)[-1].startswith("setup-"):
            found.append(f"{where}: {action} is a setup action, which may refuse a runner that is not a GitHub image")
        if "cache" in name:
            found.append(f"{where}: {action} keeps state in a cache this repo does not use")
        if not SHA.fullmatch(ref):
            found.append(f"{where}: {action} is pinned to {ref!r}, not a full commit SHA")
    return found


def image_problems(image, where):
    if not isinstance(image, str) or not DIGEST.search(image):
        return [f"{where}: image {image!r} is not pinned to a digest"]
    return []


def workflow_problems(workflow, name):
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    if not isinstance(jobs, dict) or not jobs:
        return [f"{name}: no jobs"]
    found = []
    for job_id, job in jobs.items():
        where = f"{name} job {job_id}"
        if job.get("runs-on") != FLEET:
            found.append(f"{where}: runs on {job.get('runs-on')!r}, not {FLEET!r}")
        container = job.get("container")
        if container is not None:
            found += image_problems(container.get("image") if isinstance(container, dict) else container, f"{where} container")
        services = job.get("services") or {}
        for service, spec in (services.items() if isinstance(services, dict) else [("services", services)]):
            found += image_problems(spec.get("image") if isinstance(spec, dict) else None, f"{where} service {service}")
        found += step_problems(job.get("steps"), where)
    return found


def local_problems(uses, where):
    root = LOCAL["root"]
    base = root / uses[2:].partition("@")[0]
    for file in ("action.yml", "action.yaml"):
        path = base / file
        if path.is_file():
            key = path.resolve()
            if key in LOCAL["seen"]:
                return []
            LOCAL["seen"].add(key)
            data, error = load(path)
            return [error] if error else action_problems(data, str(path.relative_to(root)))
    return [f"{where}: {uses} has no action.yml or action.yaml"]


def action_problems(action, name):
    runs = action.get("runs") if isinstance(action, dict) else None
    if not isinstance(runs, dict):
        return [f"{name}: no runs"]
    if str(runs.get("using", "")).lower() == "docker":
        image = runs.get("image")
        if not (isinstance(image, str) and image.startswith("docker://") and DIGEST.search(image)):
            return [f"{name}: Docker action image {image!r} is not a docker:// image pinned to a digest"]
        return []
    return step_problems(runs.get("steps"), name)


def load(path):
    try:
        return yaml.safe_load(path.read_text()), None
    except (OSError, yaml.YAMLError) as e:
        return None, f"{path}: unreadable: {e}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    LOCAL["root"] = args.root
    if args.files:
        workflows, actions = args.files, []
    else:
        github = args.root / ".github"
        workflows = sorted(p for p in (github / "workflows").glob("*") if p.suffix in (".yml", ".yaml"))
        actions = sorted(p for p in (github / "actions").rglob("action.*") if p.suffix in (".yml", ".yaml"))
    if not workflows:
        sys.exit("FAIL: no workflow files")
    fails = []
    for path in workflows:
        data, error = load(path)
        fails += [error] if error else workflow_problems(data, path.name)
    for path in actions:
        if path.resolve() in LOCAL["seen"]:
            continue
        LOCAL["seen"].add(path.resolve())
        data, error = load(path)
        fails += [error] if error else action_problems(data, str(path.relative_to(args.root)))
    for f in fails:
        print(f"FAIL {f}")
    if fails:
        sys.exit(f"{len(fails)} failed")
    print(
        f"PASS: every job in {len(workflows)} workflow file(s) runs on the fleet, and no step there or in "
        f"{len(actions)} local action(s) uses a setup or cache action or an unpinned action, and every step, service and job image is pinned"
    )


if __name__ == "__main__":
    main()
