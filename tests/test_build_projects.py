import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_projects as bp  # noqa: E402

CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))


class FakeGitHub:
    """Answers GitHub API paths from a dict; anything missing is a 404."""

    def __init__(self, answers):
        self.answers = answers

    def get(self, path, params=None):
        if path in self.answers:
            return 200, self.answers[path]
        return 404, None


def proj(repo, workflow="ci.yml", featured=False):
    return {"repo": repo, "title": repo.title(), "area": "Test", "featured": featured, "workflow": workflow,
            "problem": "A problem.", "build": "A build.", "shows": "something useful."}


class StatusTests(unittest.TestCase):
    def test_missing_repo_is_hidden(self):
        self.assertFalse(bp.project_status(FakeGitHub({}), "u", proj("a"))["live"])

    def test_repo_without_a_passing_run_is_hidden(self):
        gh = FakeGitHub({"/repos/u/a": {"private": False, "archived": False, "default_branch": "main"},
                         "/repos/u/a/actions/workflows/ci.yml/runs": {"total_count": 0}})
        self.assertFalse(bp.project_status(gh, "u", proj("a"))["live"])

    def test_repo_with_a_passing_run_is_live(self):
        gh = FakeGitHub({"/repos/u/a": {"private": False, "archived": False, "default_branch": "main"},
                         "/repos/u/a/actions/workflows/ci.yml/runs": {"total_count": 3}})
        self.assertTrue(bp.project_status(gh, "u", proj("a"))["live"])

    def test_archived_repo_is_hidden(self):
        gh = FakeGitHub({"/repos/u/a": {"private": False, "archived": True},
                         "/repos/u/a/actions/workflows/ci.yml/runs": {"total_count": 3}})
        self.assertFalse(bp.project_status(gh, "u", proj("a"))["live"])

    def test_design_only_repo_needs_a_readme(self):
        repo = {"/repos/u/d": {"private": False, "archived": False}}
        self.assertFalse(bp.project_status(FakeGitHub(repo), "u", proj("d", workflow=None))["live"])
        repo["/repos/u/d/readme"] = {}
        self.assertTrue(bp.project_status(FakeGitHub(repo), "u", proj("d", workflow=None))["live"])


class RenderTests(unittest.TestCase):
    def test_only_live_projects_are_linked(self):
        projects = [proj("a", featured=True), proj("b"), proj("c")]
        out = bp.render_section("u", projects, {"a"})
        self.assertIn("github.com/u/a", out)
        self.assertNotIn("github.com/u/b", out)
        self.assertNotIn("projects published", out)  # no progress counter or "next" teaser
        self.assertNotIn("Next:", out)

    def test_every_live_project_is_one_row_of_one_table(self):
        projects = [proj("a", featured=True), proj("b"), proj("c", featured=True)]
        out = bp.render_section("u", projects, {"a", "b", "c"})
        self.assertEqual(out.count("| Project | Problem it solves | What the pipeline proves |"), 1)
        rows = [line for line in out.splitlines() if line.startswith("| **[")]
        self.assertEqual(len(rows), 3)
        self.assertNotIn("<table>", out)
        self.assertNotIn("<td", out)

    def test_rows_follow_profile_json_order_not_featured(self):
        out = bp.render_section("u", [proj("a"), proj("b", featured=True)], {"a", "b"})
        self.assertLess(out.index("github.com/u/a"), out.index("github.com/u/b"))

    def test_a_row_has_title_badge_area_problem_and_proof(self):
        out = bp.render_section("u", [proj("a")], {"a"})
        self.assertIn("**[A](https://github.com/u/a)**<br>[![CI](", out)
        self.assertIn("<sub>Test</sub>", out)
        self.assertIn("| A problem. | Something useful. |", out)

    def test_the_long_build_text_stays_out_of_the_profile(self):
        self.assertNotIn("A build.", bp.render_section("u", [proj("a")], {"a"}))

    def test_nothing_live_shows_a_placeholder(self):
        out = bp.render_section("u", [proj("a")], set())
        self.assertIn("First project in progress", out)
        self.assertNotIn("| Project |", out)

    def test_pipes_in_text_do_not_break_tables(self):
        p = proj("a")
        p["problem"] = "x | y"
        self.assertIn("x \\| y", bp.render_section("u", [p], {"a"}))

    def test_replace_section_keeps_the_rest_of_the_readme(self):
        readme = f"top\n{bp.START}\nold\n{bp.END}\nbottom"
        self.assertEqual(bp.replace_section(readme, f"{bp.START}\nnew\n{bp.END}"),
                         f"top\n{bp.START}\nnew\n{bp.END}\nbottom")


class DashboardBlockTests(unittest.TestCase):
    def test_dashboard_hidden_until_a_project_is_live(self):
        self.assertNotIn("dashboard-dark.svg", bp.render_dashboard(set()))
        self.assertIn("dashboard-dark.svg", bp.render_dashboard({"a"}))
        self.assertNotIn("## Live engineering dashboard", bp.render_dashboard(set()))

    def test_dashboard_has_its_own_heading(self):
        self.assertIn("## Live engineering dashboard", bp.render_dashboard({"a"}))

    def test_dashboard_markers_replaced(self):
        readme = f"x\n{bp.DASH_START}\nold\n{bp.DASH_END}\ny"
        out = bp.replace_section(readme, bp.render_dashboard({"a"}), bp.DASH_START, bp.DASH_END)
        self.assertIn("dashboard-dark.svg", out)
        self.assertTrue(out.startswith("x\n") and out.endswith("\ny"))


class ConfigTests(unittest.TestCase):
    def test_profile_json_is_complete(self):
        keys = {"repo", "title", "area", "featured", "workflow", "problem", "build", "shows"}
        repos = [p["repo"] for p in CFG["projects"]]
        self.assertEqual(len(repos), len(set(repos)), "duplicate repo names")
        for p in CFG["projects"]:
            self.assertTrue(keys <= p.keys(), p["repo"])
        self.assertLessEqual(sum(p["featured"] for p in CFG["projects"]), 6, "GitHub pins at most six repos")


if __name__ == "__main__":
    unittest.main()
