# Native platforms and pull-request checks

**English** · [Français](fr/native-platforms.md) · [Nederlands](nl/native-platforms.md) · [Deutsch](de/native-platforms.md)

The **Native platforms** workflow runs a separate **Workshop on …** job on each GitHub-hosted runner below. Pushes and pull requests trigger the matrix. Under **Actions → Native platforms → Run workflow**, the optional `revision` input checks out the specified commit. Open the run for the commit you intend to merge.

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

Each job starts PostgreSQL 19 and runs the Django tests. A separate interoperability step builds liboqs and compares it with the portal’s `cryptography` implementation for ML-KEM-768 and ML-DSA-65. Browser tests exercise the queues of three hospitals and the graphical installer. The final Go test runs the three-hospital cryptographic protocol. The jobs run independently, so a failure on one platform leaves the other results visible.

## Platform differences

- Ubuntu ARM and Intel macOS 26 use the Chromium build pinned by Playwright. Ubuntu also installs its system dependencies. The other runners select Chrome.
- Both Intel macOS runners start PostgreSQL 19 from the universal Postgres.app distribution after checking its pinned SHA-256. It listens on the loopback interface on port `55432`. Apple Silicon uses the standard PostgreSQL setup step.
- The pinned PyTorch release supplies macOS wheels for Apple Silicon. On Intel macOS, the worker test uses the locked `psutil` dependency to check resource accounting. The other five runners run seven CPU test modules covering images, training, counting, vision benchmarks, hardware, scheduling and resources. The separate **Imagerie** workflow runs the complete imaging suite. [Imaging workflow](../.github/workflows/imaging.yml)

## Reproduce and interpret a result

From the repository root, use a configured PostgreSQL instance for the Django and browser tests. In `imaging`, use the imaging lockfile. On Ubuntu ARM and Intel macOS 26, set `WORKSHOP_BROWSER_CHANNEL=chromium` and run the Playwright install step shown in the workflow.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

In the PR’s **Checks** tab, open the exact **Workshop on …** job and its first failing step. A queued job is waiting for a runner. Dependabot’s merge script looks for all seven job names. Branch protection is configured separately in GitHub. [Workflow](../.github/workflows/platforms.yml) · [Dependabot check list](../tools/dependabot_merge.py) · [Verification and deployment status](verification.md)
