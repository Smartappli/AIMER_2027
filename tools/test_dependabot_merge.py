import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from tools import dependabot_merge as policy

REPO = "example/workshop"
HEAD = "a" * 40
MERGE = "b" * 40


def message(*types):
    rows = "".join(
        f"- dependency-name: model-{i}\n  update-type: version-update:semver-{kind}\n"
        for i, kind in enumerate(types)
    )
    return f"Update dependencies\n\n---\nupdated-dependencies:\n{rows}...\n"


class DependabotPolicyTests(unittest.TestCase):
    def setUp(self):
        self.pr = {
            "number": 17,
            "commits": 1,
            "state": "open",
            "draft": False,
            "user": {"login": "dependabot[bot]"},
            "base": {"ref": "main", "repo": {"full_name": REPO}},
            "head": {"ref": "dependabot/uv/models", "repo": {"full_name": REPO}, "sha": HEAD},
        }
        self.commit = {
            "sha": HEAD,
            "author": {"login": "dependabot[bot]"},
            "commit": {
                "verification": {"verified": True, "reason": "valid"},
                "message": message("minor", "patch"),
            },
        }
        self.green = [{"name": n, "state": "SUCCESS", "bucket": "pass"} for n in policy.REQUIRED]

    def test_signed_metadata_supports_groups_and_single_version_changes(self):
        trailer = "---\nupdated-dependencies:\n- dependency-name: example\n...\n"
        for text, expected in (
            (message("minor", "patch"), True),
            (message("minor", "major"), False),
            ("Bumps example from 1.8.9 to 1.8.10.\n" + trailer, True),
            ("Updates `example` from v1.8 to v1.9\n" + trailer, True),
            ("Bumps example from 1.9.9 to 2.0.0.\n" + trailer, False),
            ("Bumps example from 1.8 to 1.7.9.\n" + trailer, False),
            ("Bumps example from old to next.\n" + trailer, False),
            (trailer, False),
            (trailer + trailer, False),
            ("---\nupdated-dependencies: [\n...\n", False),
        ):
            with self.subTest(text=text):
                self.assertEqual(policy.eligible_dependencies(text), expected)

    def test_wrong_identity_target_or_signature_is_ineligible(self):
        for change in (
            {"draft": True},
            {"state": "closed"},
            {"user": {"login": "researcher"}},
            {"base": self.pr["base"] | {"ref": "other"}},
            {"head": self.pr["head"] | {"sha": MERGE}},
            {"head": self.pr["head"] | {"repo": {"full_name": "fork/workshop"}}},
            {"head": self.pr["head"] | {"ref": "feature"}},
        ):
            with self.subTest(change=change):
                self.assertFalse(policy.matches_pr(self.pr | change, REPO, HEAD))
        for change in (
            {"author": None},
            {"author": {"login": "researcher"}},
            {"sha": MERGE},
            {"commit": self.commit["commit"] | {"verification": {"verified": False}}},
        ):
            with self.subTest(change=change):
                self.assertFalse(policy.verified(self.commit | change, HEAD))

    def test_missing_skipped_failed_or_pending_gates_block_the_merge(self):
        for rows in (
            self.green[:-1],
            [*self.green, self.green[0] | {"bucket": "fail"}],
            [*self.green[:-1], self.green[-1] | {"state": "SKIPPED"}],
            [*self.green[:-1], self.green[-1] | {"bucket": "pending"}],
        ):
            self.assertFalse(policy.required_checks_pass(rows))
        self.assertTrue(policy.required_checks_pass(self.green))

    def test_required_jobs_match_their_workflows_and_completion_triggers(self):
        workflows = Path(__file__).resolve().parents[1] / ".github" / "workflows"

        def load(name):
            return yaml.load((workflows / name).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)

        jobs = set()
        names = set()
        for file, job_ids in (
            ("ci.yml", ("prek", "django")),
            ("imaging.yml", ("imaging", "document-indexer")),
            ("platforms.yml", ("workshop",)),
        ):
            workflow = load(file)
            self.assertIn("pull_request", workflow["on"])
            names.add(workflow["name"])
            for job_id in job_ids:
                job = workflow["jobs"][job_id]
                if "strategy" in job:
                    for os in job["strategy"]["matrix"]["os"]:
                        jobs.add(job["name"].replace("${{ matrix.os }}", os))
                else:
                    jobs.add(job["name"])
        self.assertEqual(policy.REQUIRED, jobs)
        trigger = load("dependabot-automerge.yml")["on"]["workflow_run"]
        self.assertTrue(names.issubset(trigger["workflows"]))
        self.assertIn("completed", trigger["types"])
        self.assertIn("dependabot/**", trigger["branches"])

    def test_extra_required_check_is_rechecked_only_while_pending(self):
        extra = {"name": "Additional required check", "bucket": "pending", "state": "IN_PROGRESS"}
        pending = [*self.green, extra]
        passed = [*self.green, extra | {"bucket": "pass", "state": "SUCCESS"}]
        failed = [*self.green, extra | {"bucket": "fail", "state": "FAILURE"}]
        for snapshots, expected in (
            ([self.green], True),
            ([self.green[:-1]], False),
            ([failed], False),
            ([pending, passed], True),
            ([pending, failed], False),
            ([pending] * 3, False),
        ):
            with (
                self.subTest(snapshots=snapshots),
                patch.object(policy, "gh") as gh,
                patch.object(policy.time, "sleep") as sleep,
            ):
                gh.side_effect = [
                    subprocess.CompletedProcess([], 0, json.dumps(rows)) for rows in snapshots
                ]
                self.assertEqual(policy.ready_to_merge(REPO, "17"), expected)
                self.assertEqual(sleep.call_count, len(snapshots) - 1)
                for call in gh.call_args_list:
                    self.assertIn("--required", call.args)

    def test_merge_uses_the_tested_head_and_returns_the_actual_merge_commit(self):
        for changes, rows, expected in (
            ({}, self.green, MERGE),
            ({}, self.green[:-1], None),
            ({"commits": 2}, self.green, None),
            ({"head": self.pr["head"] | {"sha": MERGE}}, self.green, None),
        ):
            with self.subTest(changes=changes, rows=rows):
                replies = [
                    [self.pr],
                    self.pr | changes,
                    [self.commit],
                    {"merged": True, "sha": MERGE},
                ]
                with (
                    patch.object(policy, "api", side_effect=replies) as api,
                    patch.object(
                        policy,
                        "gh",
                        return_value=subprocess.CompletedProcess([], 0, json.dumps(rows)),
                    ),
                ):
                    self.assertEqual(policy.merge(REPO, HEAD), expected)
                writes = [c.args for c in api.call_args_list if "--method" in c.args]
                if expected:
                    self.assertEqual(
                        writes,
                        [
                            (
                                f"repos/{REPO}/pulls/17/merge",
                                "--method",
                                "PUT",
                                "-f",
                                f"sha={HEAD}",
                                "-f",
                                "merge_method=merge",
                            )
                        ],
                    )
                else:
                    self.assertEqual(writes, [])
