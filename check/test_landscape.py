import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import landscape

REPO = "acme/shard"
OWNED = {
    "fbx.repo": REPO,
    "fbx.paths": "crates/core,crates/io",
    "fbx.spec": f"https://github.com/{REPO}/blob/main/specs/1.md",
    "fbx.owner": "A: Rahul; R: Claude Code",
    "fbx.reuse": "None",
    "fbx.build": "The engine",
}


def workspace(props=None, rel=None):
    p = dict(OWNED, **(props or {}))
    return {
        "model": {
            "people": [{"id": "1", "name": "Trader", "description": "Trades", "properties": {"structurizr.dsl.identifier": "trader"},
                        "relationships": [rel or {"id": "9", "sourceId": "1", "destinationId": "3", "description": "Places orders", "technology": "HTTPS"}]}],
            "softwareSystems": [
                {"id": "2", "name": "Coinbase", "description": "Feed", "tags": "Element,Software System,External",
                 "properties": {"fbx.reuse": "Coinbase", "fbx.link": "https://coinbase.com", "structurizr.dsl.identifier": "coinbase"}},
                {"id": "3", "name": "shard", "description": "The shard", "tags": "Element,Software System",
                 "properties": dict(p, **{"structurizr.dsl.identifier": "shard"}),
                 "containers": [{"id": "4", "name": "core", "description": "Clears", "technology": "Rust",
                                 "properties": dict(p, **{"fbx.paths": "crates/core", "structurizr.dsl.identifier": "shard.core"}),
                                 "relationships": [{"id": "10", "sourceId": "4", "destinationId": "2", "description": "Reads the book", "technology": "HTTPS"}]}]},
            ],
        }
    }


class Fake:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def get(self, path):
        self.calls.append(path)
        if path not in self.answers:
            return 404, None
        status, body = self.answers[path]
        if status not in (200, 404):
            raise landscape.Fatal(f"GET {path} answered {status}")
        return status, body


def repo_answers(paths_on_main=(), pulls=(), files=None, refs=None):
    a = {
        f"/repos/{REPO}": (200, {"default_branch": "main"}),
        f"/repos/{REPO}/commits/main": (200, {"sha": "abc1234def"}),
        f"/repos/{REPO}/pulls?state=open&per_page=100&page=1": (200, list(pulls)),
        f"/repos/{REPO}/pulls?state=open&per_page=100&page=2": (200, []),
    }
    for path in paths_on_main:
        a[f"/repos/{REPO}/contents/{path}?ref=main"] = (200, {})
    for n, fs in (files or {}).items():
        a[f"/repos/{REPO}/pulls/{n}/files?per_page=100&page=1"] = (200, fs)
        a[f"/repos/{REPO}/pulls/{n}/files?per_page=100&page=2"] = (200, [])
    for (ref, path) in refs or ():
        a[f"/repos/{REPO}/contents/{path}?ref={ref}"] = (200, {})
    return a


def shard_status(answers, props=None):
    ws = workspace(props)
    elements = landscape.flatten(ws)
    resolver = landscape.Resolver(Fake(answers))
    shard = next(e for e in elements if e["key"] == "shard")
    return resolver.status(shard)


class StatusRules(unittest.TestCase):
    def test_every_path_on_main_is_built(self):
        s = shard_status(repo_answers(["crates/core", "crates/io", "specs/1.md"]))
        self.assertEqual((s["status"], s["spec"]), ("built", "approved"))

    def test_some_paths_on_main_is_partly_built(self):
        s = shard_status(repo_answers(["crates/core", "specs/1.md"]))
        self.assertEqual((s["status"], s["missing"]), ("partly built", ["crates/io"]))

    def test_an_open_pull_request_adding_a_file_under_a_path_is_in_progress(self):
        pulls = [{"number": 7, "head": {"ref": "feat/core"}}]
        files = {7: [{"filename": "crates/core/src/lib.rs", "status": "added"}]}
        s = shard_status(repo_answers(["specs/1.md"], pulls, files))
        self.assertEqual((s["status"], s["prs"]), ("in progress", [7]))

    def test_a_pull_request_that_only_removes_files_is_not_progress(self):
        pulls = [{"number": 8, "head": {"ref": "chore/rm"}}]
        files = {8: [{"filename": "crates/core/old.rs", "status": "removed"}]}
        s = shard_status(repo_answers(["specs/1.md"], pulls, files))
        self.assertEqual(s["status"], "proposed")

    def test_a_repo_that_does_not_exist_is_proposed(self):
        s = shard_status({}, {"fbx.spec": "https://claude.ai/artifact/X"})
        self.assertEqual((s["status"], s["spec"], s["commit"]), ("proposed", "plan", None))

    def test_a_spec_only_on_an_open_pull_requests_branch_is_a_draft(self):
        pulls = [{"number": 3, "head": {"ref": "spec/one"}}]
        answers = repo_answers(["crates/core", "crates/io"], pulls, {3: []}, [("spec/one", "specs/1.md")])
        s = shard_status(answers, {"fbx.spec": f"https://github.com/{REPO}/blob/spec/one/specs/1.md"})
        self.assertEqual(s["spec"], "draft")

    def test_a_main_link_to_a_spec_only_an_open_pull_request_adds_is_a_draft(self):
        pulls = [{"number": 4, "head": {"ref": "spec/one"}}]
        files = {4: [{"filename": "specs/1.md", "status": "added"}]}
        s = shard_status(repo_answers(["crates/core", "crates/io"], pulls, files))
        self.assertEqual(s["spec"], "draft")

    def test_a_dead_spec_link_stops_the_run(self):
        with self.assertRaisesRegex(landscape.Fatal, "dead spec link"):
            shard_status(repo_answers(["crates/core", "crates/io"]))

    def test_a_forbidden_answer_stops_the_run_and_never_reads_as_absent(self):
        answers = repo_answers(["specs/1.md"])
        answers[f"/repos/{REPO}/contents/crates/core?ref=main"] = (403, None)
        with self.assertRaisesRegex(landscape.Fatal, "403"):
            shard_status(answers)

    def test_a_server_error_stops_the_run(self):
        answers = repo_answers(["specs/1.md"])
        answers[f"/repos/{REPO}"] = (502, None)
        with self.assertRaisesRegex(landscape.Fatal, "502"):
            shard_status(answers)

    def test_pull_request_lists_are_read_page_by_page(self):
        pulls = [{"number": 5, "head": {"ref": "a"}}]
        answers = repo_answers(["specs/1.md"], pulls, {5: []})
        answers[f"/repos/{REPO}/pulls?state=open&per_page=100&page=2"] = (200, [{"number": 6, "head": {"ref": "b"}}])
        answers[f"/repos/{REPO}/pulls?state=open&per_page=100&page=3"] = (200, [])
        answers[f"/repos/{REPO}/pulls/6/files?per_page=100&page=1"] = (200, [{"filename": "crates/io/x.rs", "status": "modified"}])
        answers[f"/repos/{REPO}/pulls/6/files?per_page=100&page=2"] = (200, [])
        s = shard_status(answers)
        self.assertEqual((s["status"], s["prs"]), ("in progress", [6]))


class ModelCheck(unittest.TestCase):
    def errors(self, props=None, rel=None):
        ws = workspace(props, rel)
        return landscape.check_model(landscape.flatten(ws), landscape.relations(ws))

    def test_a_complete_model_passes(self):
        self.assertEqual(self.errors(), [])

    def test_a_missing_or_empty_property_fails(self):
        self.assertTrue(any("fbx.build" in e for e in self.errors({"fbx.build": ""})))

    def test_owner_needs_exactly_one_accountable_person(self):
        self.assertTrue(any("one A" in e for e in self.errors({"fbx.owner": "R: Claude Code"})))
        self.assertTrue(any("one A" in e for e in self.errors({"fbx.owner": "A: Rahul; A: Someone"})))

    def test_a_repo_must_be_owner_slash_name(self):
        self.assertTrue(any("fbx.repo" in e for e in self.errors({"fbx.repo": "shard"})))

    def test_a_spec_must_be_an_https_url(self):
        self.assertTrue(any("fbx.spec" in e for e in self.errors({"fbx.spec": "specs/1.md"})))

    def test_implied_relationships_are_not_counted_twice(self):
        ws = workspace()
        ws["model"]["softwareSystems"][1]["relationships"] = [
            {"id": "11", "sourceId": "3", "destinationId": "2", "description": "Reads the book", "technology": "HTTPS", "linkedRelationshipId": "10"}]
        self.assertEqual([r["id"] for r in landscape.relations(ws)], ["9", "10"])

    def test_a_relationship_needs_what_flows_and_how(self):
        rel = {"id": "9", "sourceId": "1", "destinationId": "3", "description": "Places orders"}
        self.assertTrue(any("technology" in e for e in self.errors(rel=rel)))


class Page(unittest.TestCase):
    def test_the_page_has_a_row_per_element_and_an_edge_per_relationship(self):
        ws = workspace()
        elements, rels = landscape.flatten(ws), landscape.relations(ws)
        results = {
            "3": {"status": "built", "present": ["crates/core", "crates/io"], "missing": [], "prs": [], "spec": "approved", "commit": "abc1234"},
            "4": {"status": "in progress", "present": [], "missing": ["crates/core"], "prs": [7], "spec": "approved", "commit": "abc1234"},
        }
        html = landscape.render(elements, rels, results, {"made": "2026-11-10T00:00:00Z", "commits": {REPO: "abc1234"}}, None)
        for e in elements:
            self.assertIn(f'id="row-{e["id"]}"', html)
        self.assertEqual(len(re.findall(r"-->\|", html)), len(rels))
        self.assertIn("in progress", html)
        self.assertIn(f"https://github.com/{REPO}/pull/7", html)
        self.assertIn("A: Rahul; R: Claude Code", html)
        self.assertIn("The engine", html)

    def test_changes_since_the_last_run_are_listed(self):
        ws = workspace()
        elements, rels = landscape.flatten(ws), landscape.relations(ws)
        now = {"3": {"status": "built", "present": [], "missing": [], "prs": [], "spec": "approved", "commit": "abc1234"}}
        before = {"elements": {"3": {"name": "shard", "status": "in progress"}}}
        moved = landscape.moved(elements, now, before)
        self.assertEqual(moved, [("shard", "in progress", "built")])
        html = landscape.render(elements, rels, now, {"made": "t", "commits": {}}, before)
        self.assertIn("in progress → built", html)

    def test_status_json_carries_each_elements_status_and_the_commits_read(self):
        ws = workspace()
        elements = landscape.flatten(ws)
        now = {"3": {"status": "built", "present": [], "missing": [], "prs": [], "spec": "approved", "commit": "abc1234"}}
        data = json.loads(landscape.status_json(elements, now, {"made": "t", "commits": {REPO: "abc1234"}}))
        self.assertEqual(data["elements"]["3"], {"name": "shard", "status": "built"})
        self.assertEqual(data["commits"], {REPO: "abc1234"})


if __name__ == "__main__":
    unittest.main()
