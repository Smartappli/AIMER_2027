import json
import re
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
                    self.assertEqual(
                        workflow["on"]["workflow_call"]["inputs"]["macos_only"],
                        {"type": "boolean", "default": "false"},
                    )
                    self.assertEqual(
                        job["continue-on-error"], "${{ startsWith(matrix.os, 'macos-') }}"
                    )
                    matrix = re.fullmatch(
                        r"\$\{\{\s*fromJSON\(\s*inputs\.macos_only\s*&&\s*'([^']+)'"
                        r"\s*\|\|\s*'([^']+)'\s*\)\s*\}\}",
                        job["strategy"]["matrix"]["os"],
                    )
                    self.assertIsNotNone(matrix)
                    optional, required = map(json.loads, matrix.groups())
                    self.assertCountEqual(
                        optional, ["macos-15", "macos-15-intel", "macos-26", "macos-26-intel"]
                    )
                    self.assertCountEqual(
                        required, ["ubuntu-26.04", "ubuntu-26.04-arm", "windows-2025"]
                    )
                    jobs.update(job["name"].replace("${{ matrix.os }}", os) for os in required)
                else:
                    jobs.add(job["name"])
        self.assertEqual(policy.REQUIRED, jobs)
        automation = load("dependabot-automerge.yml")
        trigger = automation["on"]["workflow_run"]
        macos = load("native-macos.yml")
        self.assertIn("pull_request", macos["on"])
        self.assertEqual(macos["jobs"]["macos"]["uses"], "./.github/workflows/platforms.yml")
        self.assertEqual(macos["jobs"]["macos"]["with"]["macos_only"], "true")
        self.assertNotIn(macos["name"], trigger["workflows"])
        dispatch = automation["jobs"]["verify-merge"]["steps"]
        self.assertNotIn("native-macos.yml", dispatch[0]["run"])
        self.assertIn("gh workflow run native-macos.yml", dispatch[1]["run"])
        self.assertEqual(dispatch[1]["continue-on-error"], "true")
        self.assertTrue(names.issubset(trigger["workflows"]))
        self.assertIn("completed", trigger["types"])
        self.assertIn("dependabot/**", trigger["branches"])

    def test_linux_arm_is_mandatory_even_when_only_other_jobs_have_branch_protection(self):
        arm = next(row for row in self.green if row["name"] == "Workshop on ubuntu-26.04-arm")
        protected = [row for row in self.green if row != arm]
        queued = {"name": "macos / Workshop on macos-26", "state": "QUEUED", "bucket": "pending"}
        failed = queued | {
            "name": "macos / Workshop on macos-15",
            "state": "FAILURE",
            "bucket": "fail",
        }
        for rows, code, expected in (
            ([*protected, arm, queued], 8, True),
            ([*protected, arm, failed], 1, True),
            ([*protected, queued], 8, False),
            ([*protected, arm | {"state": "FAILURE", "bucket": "fail"}], 1, False),
        ):
            with self.subTest(rows=rows), patch.object(policy, "gh") as gh:
                gh.side_effect = lambda *args: (
                    subprocess.CompletedProcess([], 0, json.dumps(protected))
                    if "--required" in args
                    else subprocess.CompletedProcess([], code, json.dumps(rows))
                )
                self.assertEqual(policy.ready_to_merge(REPO, "17"), expected)
                self.assertEqual(gh.call_count, 2 if expected else 1)

    def test_extra_required_check_is_rechecked_only_while_pending(self):
        extra = {"name": "Additional required check", "bucket": "pending", "state": "IN_PROGRESS"}
        pending = [extra]
        passed = [extra | {"bucket": "pass", "state": "SUCCESS"}]
        failed = [extra | {"bucket": "fail", "state": "FAILURE"}]
        for snapshots, expected in (
            ([passed], True),
            ([failed], False),
            ([[failed[0] | {"name": "macos / Workshop on macos-26"}]], False),
            ([pending, passed], True),
            ([pending, failed], False),
            ([pending] * 3, False),
        ):
            with (
                self.subTest(snapshots=snapshots),
                patch.object(policy, "gh") as gh,
                patch.object(policy.time, "sleep") as sleep,
            ):
                snapshots_iter = iter(snapshots)
                gh.side_effect = lambda *args: subprocess.CompletedProcess(
                    [], 0, json.dumps(next(snapshots_iter) if "--required" in args else self.green)
                )
                self.assertEqual(policy.ready_to_merge(REPO, "17"), expected)
                self.assertEqual(sleep.call_count, len(snapshots) - 1)
                self.assertEqual(
                    ["--required" in call.args for call in gh.call_args_list],
                    [False, True] * len(snapshots),
                )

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
