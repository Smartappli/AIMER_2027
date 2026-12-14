# Native platforms and pull-request checks

**English** · [Français](fr/native-platforms.md) · [Nederlands](nl/native-platforms.md) · [Deutsch](de/native-platforms.md)

On each push and pull request, **Native platforms** runs the two Ubuntu jobs and the Windows job. **Native macOS (optional)** runs the four Mac jobs independently using the same test steps. A queue or failure on macOS leaves the other workflow free to finish. To reproduce a run, select the relevant workflow in **Actions → Run workflow** and enter the commit in the optional `revision` field.

| Runner | Architecture | Browser and imaging coverage |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome and selected CPU imaging tests |
| `ubuntu-26.04-arm` | ARM64 | Playwright Chromium and selected CPU imaging tests |
| `macos-15` | ARM64 | Chrome and selected CPU imaging tests |
| `macos-15-intel` | x86-64 | Chrome and native worker resource accounting |
| `macos-26` | ARM64 | Chrome and selected CPU imaging tests |
| `macos-26-intel` | x86-64 | Playwright Chromium and native worker resource accounting |
| `windows-2025` | x86-64 | Chrome and selected CPU imaging tests |

## What every runner verifies

Each job starts PostgreSQL 19 and runs the Django tests. A separate interoperability step builds liboqs and compares it with the portal’s `cryptography` implementation for ML-KEM-768 and ML-DSA-65. Browser tests cover the queues of three hospitals, the graphical installer and all 32 hands-on labs ([1–8](drift-lab.md), [9–16](more-labs.md), [17–24](advanced-labs.md) and [25–32](audit-labs.md)) offline in four languages. The final Go test runs the three-hospital cryptographic protocol. The jobs run independently, so a failure on one platform leaves the other results visible.

## Platform differences

- Ubuntu ARM and Intel macOS 26 use the Chromium build pinned by Playwright. Ubuntu also installs its system dependencies. The other runners select Chrome.
- Both Intel macOS runners start PostgreSQL 19 from the universal Postgres.app distribution after checking its pinned SHA-256. It listens on the loopback interface on port `55432`. Apple Silicon uses the standard PostgreSQL setup step.
- The pinned PyTorch release supplies macOS wheels for Apple Silicon. On Intel macOS, the worker test uses the locked `psutil` dependency to check resource accounting. The other five runners check image profiles and run CPU tests covering training, counting, benchmarks, hardware, scheduling, resources and drift by site and device. The separate **Imagerie** workflow runs the complete imaging suite. [Imaging workflow](../.github/workflows/imaging.yml)

## Reproduce and interpret a result

From the repository root, use a configured PostgreSQL instance for the Django and browser tests. In `imaging`, use the imaging lockfile. On Ubuntu ARM and Intel macOS 26, set `WORKSHOP_BROWSER_CHANNEL=chromium` and run the Playwright install step shown in the workflow.

To test only the offline labs in Chrome, run `uv run --locked --only-group browser python -m unittest tools.browser_drift_lab` from the repository root. These tests run without PostgreSQL.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer tools.browser_drift_lab --noinput
```

In the PR’s **Checks** tab, open the relevant **Workshop on …** job and its first failing step. The [rules for `main`](https://api.github.com/repos/Smartappli/AIMER_2027/rules/branches/main) require Ubuntu x86-64, Ubuntu ARM64 and Windows, plus four CI and imaging checks. Dependabot also honors any additional checks required by GitHub. All four macOS results are advisory. [Workflow](../.github/workflows/platforms.yml) · [Optional macOS workflow](../.github/workflows/native-macos.yml) · [Dependabot check list](../tools/dependabot_merge.py) · [Verification and deployment status](verification.md)
