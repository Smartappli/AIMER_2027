"""Merge a Dependabot revision only after GitHub has verified its commit and required checks."""

import json
import os
import re
import subprocess
import time

import yaml

SHA = re.compile(r"[0-9a-f]{40}")
ALLOWED = {"version-update:semver-patch", "version-update:semver-minor"}
REQUIRED = {
    "Contrôles prek",
    "Tests Django sur trois hôpitaux",
    "Tests imagerie et benchmark de comptage",
    "Docling OCR and evidence cells",
    "Workshop on ubuntu-26.04",
    "Workshop on ubuntu-26.04-arm",
    "Workshop on macos-15",
    "Workshop on macos-15-intel",
    "Workshop on macos-26",
    "Workshop on macos-26-intel",
    "Workshop on windows-2025",
}


def version_pair_is_eligible(old, new):
    if not all(re.fullmatch(r"v?\d+(?:\.\d+){1,2}", s) for s in (old, new)):
        return False
    before, after = (tuple(map(int, s.removeprefix("v").split("."))) for s in (old, new))
    return before[0] == after[0] and (*before, 0)[:3] < (*after, 0)[:3]


def eligible_dependencies(message):
    documents = re.findall(r"^---\n(.*?)^\.\.\.[ \t]*$", message, re.MULTILINE | re.DOTALL)
    if len(documents) != 1:
        return False
    try:
        manifest = yaml.safe_load(documents[0])
    except yaml.YAMLError:
        return False
    updates = manifest.get("updated-dependencies") if isinstance(manifest, dict) else None
    if not isinstance(updates, list) or not updates:
        return False
    for update in updates:
        if not isinstance(update, dict) or not isinstance(update.get("dependency-name"), str):
            return False
        if "update-type" in update:
            if not isinstance(update["update-type"], str) or update["update-type"] not in ALLOWED:
                return False
            continue
        name = re.escape(update["dependency-name"])
        pairs = re.findall(rf"^Updates `{name}` from (\S+) to (\S+)$", message, re.MULTILINE)
        if not pairs and len(updates) == 1:
            pairs = re.findall(r"^Bumps .+? from (\S+) to (\S+?)\.$", message, re.MULTILINE)
        if len(pairs) != 1 or not version_pair_is_eligible(*pairs[0]):
            return False
    return True


def matches_pr(pr, repo, revision):
    return (
        pr["state"] == "open"
        and not pr["draft"]
        and pr["user"]["login"] == "dependabot[bot]"
        and pr["base"]["ref"] == "main"
        and pr["base"]["repo"]["full_name"] == repo
        and (pr["head"].get("repo") or {}).get("full_name") == repo
        and pr["head"]["sha"] == revision
        and pr["head"]["ref"].startswith("dependabot/")
    )


def verified(commit, revision):
    signature = commit["commit"]["verification"]
    return (
        commit["sha"] == revision
        and (commit.get("author") or {}).get("login") == "dependabot[bot]"
        and signature["verified"] is True
        and signature["reason"] == "valid"
        and eligible_dependencies(commit["commit"]["message"])
    )


def required_checks_pass(rows):
    checks = [r for r in rows if r["name"] in REQUIRED]
    return {r["name"] for r in checks} == REQUIRED and all(
        r["bucket"] == "pass" and r["state"] == "SUCCESS" for r in checks
    )


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")


def api(path, *args):
    result = gh("api", path, *args)
    result.check_returncode()
    return json.loads(result.stdout)


def ready_to_merge(repo, number):
    for attempt in range(3):
        result = gh(
            "pr", "checks", number, "--repo", repo, "--required", "--json", "name,state,bucket"
        )
        if result.returncode not in (0, 1, 8) or not result.stdout.strip():
            result.check_returncode()
        rows = json.loads(result.stdout)
        if not required_checks_pass(rows):
            # CI, Imagerie and Native platforms each trigger a fresh evaluation on completion.
            return False
        if any(row["bucket"] in {"fail", "cancel"} for row in rows):
            return False
        if not any(row["bucket"] == "pending" for row in rows):
            return True
        # A separate required check can finish just after the seven workshop checks.
        if attempt < 2:
            time.sleep(15)
    return False


def merge(repo, revision):
    if not SHA.fullmatch(revision):
        raise ValueError("Invalid workflow revision")
    base = f"repos/{repo}"
    candidates = [
        pr["number"]
        for pr in api(f"{base}/commits/{revision}/pulls")
        if matches_pr(pr, repo, revision)
    ]
    if len(candidates) != 1:
        return None
    number = str(candidates[0])
    path = f"{base}/pulls/{number}"
    pr = api(path)
    if not matches_pr(pr, repo, revision) or pr["commits"] != 1:
        return None
    commits = api(path + "/commits")
    if len(commits) != 1 or not verified(commits[0], revision):
        return None
    if not ready_to_merge(repo, number):
        return None
    # GitHub enforces branch protection and checks the expected head again during the merge.
    result = api(
        path + "/merge", "--method", "PUT", "-f", f"sha={revision}", "-f", "merge_method=merge"
    )
    if result.get("merged") is not True or not SHA.fullmatch(result.get("sha", "")):
        raise RuntimeError("GitHub did not confirm the merge")
    return result["sha"]


if __name__ == "__main__":
    merged = merge(os.environ["GITHUB_REPOSITORY"], os.environ["TESTED_REVISION"])
    if merged:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"revision={merged}", file=output)
