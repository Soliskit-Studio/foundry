"""Offline tests for the gate scripts that run in this repository."""

import inspect
import unittest
from pathlib import Path

import check_pr_description
import check_pr_title
import run_check
import run_title_check

SCRIPTS = Path(__file__).resolve().parent
TEMPLATE = (SCRIPTS.parent / "pull_request_template.md").read_text()
IDENT = "David Solis <doze.inept.0n@icloud.com> 1700000000 -0800"


def filled_body(old="", new=""):
    """The template with every prompt answered, then one edit by the test."""
    text = TEMPLATE
    text = text.replace("* [ ] **No Class Needed:**", "* [x] **No Class Needed:**")
    for label in check_pr_description.QUESTIONS:
        text = text.replace("* **" + label + ":**", "* **" + label + ":** No.")
    text = text.replace(
        "## What this changes\n", "## What this changes\nFixes a typo.\n", 1
    )
    return text.replace(old, new) if old else text


class TitleCheck(unittest.TestCase):
    def test_plain_title_passes(self):
        self.assertEqual(check_pr_title.check("Fix the typo"), [])

    def test_leading_bracket_tag_fails(self):
        self.assertEqual(len(check_pr_title.check("[CI] Fix the typo")), 1)

    def test_bracket_later_in_title_passes(self):
        self.assertEqual(check_pr_title.check("Fix the [CI] typo"), [])


class DescriptionCheck(unittest.TestCase):
    def errors(self, body):
        if "changed_paths" in inspect.signature(check_pr_description.check).parameters:
            return check_pr_description.check(body, [], TEMPLATE)
        return check_pr_description.check(body, TEMPLATE)

    def test_untouched_template_fails(self):
        self.assertNotEqual(self.errors(TEMPLATE), [])

    def test_answered_template_passes(self):
        self.assertEqual(self.errors(filled_body()), [])

    def test_unanswered_prompt_fails(self):
        body = filled_body().replace("* **Gates:** No.", "* **Gates:**")
        self.assertIn("Replace the Gates prompt with an answer.", self.errors(body))

    def test_no_class_selected_fails(self):
        body = filled_body().replace("* [x] **No Class", "* [ ] **No Class")
        self.assertIn("Select one or more recognized classes.", self.errors(body))

    def test_no_class_needed_cannot_combine(self):
        body = filled_body().replace("* [ ] **Refactor:**", "* [x] **Refactor:**")
        self.assertIn(
            "No Class Needed cannot be combined with another class.",
            self.errors(body),
        )

    def test_repeated_class_fails(self):
        body = filled_body()
        line = next(x for x in body.splitlines() if x.startswith("* [x] **No Class"))
        self.assertIn(
            "Do not repeat a selected class.",
            self.errors(body.replace(line, line + "\n" + line)),
        )

    def test_code_fence_fails(self):
        body = filled_body("Fixes a typo.", "Fixes a typo.\n```\ncode\n```")
        self.assertIn(
            "Code fences are not supported in the required description.",
            self.errors(body),
        )

    def test_html_element_fails(self):
        body = filled_body("Fixes a typo.", "Fixes a <b>typo</b>.")
        self.assertIn(
            "HTML elements are not supported in the required description.",
            self.errors(body),
        )

    def test_unclosed_comment_fails(self):
        body = filled_body("Fixes a typo.", "Fixes a typo. -->")
        self.assertIn(
            "Close every HTML comment before the required description.",
            self.errors(body),
        )

    def test_nested_heading_fails(self):
        body = filled_body("Fixes a typo.", "### Detail\nFixes a typo.")
        self.assertIn(
            "Nested headings are not supported in the required description.",
            self.errors(body),
        )

    def test_missing_section_fails(self):
        body = filled_body().replace("## Class", "## Kind")
        self.assertIn("Keep exactly one Class section.", self.errors(body))


class FakeApi:
    """A GitHub API double: serves one open PR and records every write."""

    def __init__(self, title="Fix the typo", head="a" * 40, state="open"):
        self.pr = {
            "number": 7,
            "state": state,
            "title": title,
            "head": {"sha": head},
            "base": {"ref": "main", "repo": {"full_name": "acme/repo"}},
        }
        self.posts = []

    def __call__(self, method, path, payload=None):
        if method == "POST":
            self.posts.append((path, payload))
            return {}
        if "/pulls?" in path:
            return [self.pr]
        return self.pr


class TitleAdapter(unittest.TestCase):
    def test_good_title_posts_success_to_event_commit(self):
        api = FakeApi()
        self.assertEqual(run_title_check.run(api, "acme/repo", 7, "a" * 40), [])
        path, payload = api.posts[-1]
        self.assertEqual(path, "/repos/acme/repo/statuses/" + "a" * 40)
        self.assertEqual(payload["state"], "success")

    def test_tagged_title_posts_failure(self):
        api = FakeApi(title="[CI] Fix")
        errors = run_title_check.run(api, "acme/repo", 7, "a" * 40)
        self.assertEqual(len(errors), 1)
        self.assertEqual(api.posts[-1][1]["state"], "failure")

    def test_head_that_is_not_the_event_commit_posts_error(self):
        api = FakeApi(head="b" * 40)
        with self.assertRaises(ValueError):
            run_title_check.run(api, "acme/repo", 7, "a" * 40)
        self.assertEqual([p[1]["state"] for p in api.posts], ["error"])

    def test_closed_pr_posts_error(self):
        api = FakeApi(state="closed")
        with self.assertRaises(ValueError):
            run_title_check.run(api, "acme/repo", 7, "a" * 40)
        self.assertEqual([p[1]["state"] for p in api.posts], ["error"])

    def test_other_base_branch_posts_error(self):
        api = FakeApi()
        api.pr["base"]["ref"] = "dev"
        with self.assertRaises(ValueError):
            run_title_check.run(api, "acme/repo", 7, "a" * 40)
        self.assertEqual([p[1]["state"] for p in api.posts], ["error"])


class DescriptionAdapter(unittest.TestCase):
    def check(
        self,
        *,
        body=None,
        changed_files=1,
        expected=None,
        error=None,
        state="open",
        base_ref="main",
        event=None,
    ):
        repo = "acme/repo"
        head = "a" * 40
        event = event or head
        prefix = f"/repos/{repo}"
        pr = {
            "number": 5,
            "state": state,
            "head": {"sha": head},
            "base": {"ref": base_ref, "repo": {"full_name": repo}},
            "body": filled_body() if body is None else body,
            "changed_files": changed_files,
        }
        reads = {
            f"{prefix}/pulls/5": pr,
            f"{prefix}/pulls?state=open&per_page=100&page=1": [pr],
            f"{prefix}/pulls/5/files?per_page=100&page=1": [{"filename": "README.md"}],
        }
        posts = []

        def api(method, path, payload=None):
            if method == "GET" and path in reads:
                if state == "closed" or base_ref != "main":
                    self.assertEqual(path, f"{prefix}/pulls/5")
                return reads[path]
            if method == "POST" and path == f"{prefix}/statuses/{expected or event}":
                self.assertEqual(payload["context"], "PR description")
                posts.append(payload["state"])
                return {}
            self.fail(f"Unexpected API call: {method} {path}")

        if error is None:
            errors = run_check.run(api, repo, 5, TEMPLATE, event, expected)
            self.assertEqual(bool(errors), body is not None)
        else:
            with self.assertRaisesRegex(ValueError, error):
                run_check.run(api, repo, 5, TEMPLATE, event, expected)
        return posts

    def test_valid_description_posts_success_on_the_current_head(self):
        self.assertEqual(self.check(), ["pending", "success"])

    def test_stale_event_never_certifies_new_head(self):
        self.assertEqual(
            self.check(event="b" * 40, error="PR changed during read"),
            ["pending", "error"],
        )

    def test_untouched_template_posts_failure(self):
        self.assertEqual(self.check(body=TEMPLATE), ["pending", "failure"])

    def test_closed_pull_request_posts_error(self):
        self.assertEqual(
            self.check(state="closed", error="PR is not open"), ["pending", "error"]
        )

    def test_non_main_pull_request_posts_error(self):
        self.assertEqual(
            self.check(base_ref="release", error="Only this repository main branch"),
            ["pending", "error"],
        )

    def test_incomplete_file_list_posts_error(self):
        posts = self.check(changed_files=2, error="Incomplete or drifting")
        self.assertEqual(posts, ["pending", "error"])

    def test_recovery_keeps_status_on_the_expected_commit(self):
        posts = self.check(expected="c" * 40, error="differs from the expected commit")
        self.assertEqual(posts, ["pending", "error"])


if __name__ == "__main__":
    unittest.main()
