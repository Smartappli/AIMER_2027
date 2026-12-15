# Install the workshop at a hospital

**English** · [Français](fr/hospital-installation.md) · [Nederlands](nl/hospital-installation.md) · [Deutsch](de/hospital-installation.md)

If your hospital has invited you to an existing portal, open the address in the invitation. To set up the service, hospital IT staff open `install-hospital.cmd` on Windows or run `./install-hospital.command` from the repository on macOS or Linux. The installer opens in a local browser. Leave the terminal open while you work. The installer is available in English, French, Dutch and German.

The browser assistant can access the operator’s home directory by default. To use dedicated volumes, set `AIMER_INSTALLER_ROOTS` before starting the launcher. List existing absolute directories, separated by `;` on Windows or `:` on Linux and macOS. This list also limits manually entered paths.

## Start from a native package

Verify the GitHub attestation for the Windows ZIP first. In a new, empty directory, open [PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature) and enter the full path of that same ZIP when prompted. Extract it and inspect the signature before running the launcher. Check for `Valid`, a timestamp certificate and the exact publisher subject supplied separately by your administrator.

```powershell
$archive = Read-Host 'Full path to the verified ZIP'
Expand-Archive -LiteralPath $archive -DestinationPath . -ErrorAction Stop
$sig = Get-AuthenticodeSignature -LiteralPath .\aimer\aimer.exe
$sig.Status
$sig.SignerCertificate.Subject
$sig.TimeStamperCertificate.Subject
```

The updated Windows installer checks the embedded Authenticode signature after GitHub verification. Applying an update also requires the same publisher subject as the running installer. Older unsigned installers cannot provide this continuity check. Verify the first signed package independently before migration. An offline GitHub bundle does not supply the Windows trust chain. Never install a rehearsal CA in the Windows trust store.

After these checks pass, open `aimer.exe` on Windows. On Linux or macOS, extract the complete verified archive and run `./aimer` from the extracted `aimer` directory. Leave `app` and `_internal` beside the executable. [PyInstaller](https://pyinstaller.org/en/stable/runtime-information.html) bundles Python and the installer libraries. You still need Docker, Compose and network access to build the service images. In the commands below, replace `uv run --locked python -m tools.install_hospital` with that executable. With a prepared directory, `validate` checks Compose without starting services.

Maintainers can run `uv run --managed-python --locked --only-group installer python tools/build_hospital_package.py --output packages --compose` on the target platform. The **Native hospital installers** workflow also produces test packages. The Git tree in `version.json` identifies the sources. The adjacent SHA-256 file detects transfer errors. Verify provenance separately before deployment.

## Check a new machine

Choose **Check this computer** in the assistant before entering an email address or worker token. The check uses only the destination, installation mode and, for a portal, both ports. It checks access to the disk, Docker in Linux container mode and Compose. If a port is busy, choose **Change port** to focus the affected field. Enter a free port and check again. **Install** repeats the checks before writing any files for a new site. **Prepare only** still works without Docker. Use `doctor` below for capacity thresholds and optional network checks.

If a TLS inspection proxy interrupts Go or Python downloads, ask IT for the public CA certificate in PEM format. Check its fingerprint independently. Keep the file outside the source tree. In the shell that starts the installer, set `AIMER_BUILD_CA_FILE` to its absolute path before running `up` or `update apply`.

```powershell
$env:AIMER_BUILD_CA_FILE = "C:\AIMER-IT\proxy-ca.pem"
```

```sh
export AIMER_BUILD_CA_FILE=/etc/aimer/proxy-ca.pem
```

[BuildKit](https://docs.docker.com/build/building/secrets/) mounts the certificate only for dependency downloads. A temporary bundle combines it with the image’s system roots for Go and [uv](https://docs.astral.sh/uv/concepts/authentication/certificates/). Its [digest invalidates cached steps](https://docs.docker.com/build/cache/invalidation/) when the CA changes. Do not supply private keys. `--ca-file` configures the running worker separately. Image pulls still use the Docker engine’s trust settings.

Start with the sources, uv, Docker and the Compose plugin in Linux container mode. The launcher can also use Python 3.15 with cryptography. From the project root, choose a directory that does not exist yet. On Windows, replace the example path with a private path on your drive.

```sh
uv run --locked --no-dev python -m tools.install_hospital --directory /srv/aimer/north doctor
```

The check creates no files in the destination and generates no credentials. It tries both local ports (override with `--port` and `--gateway-port`, or skip with `--node`). Set your own limits in MiB with `--min-disk-mib` and `--min-memory-mib`. Both default to zero. Disk space refers to the destination filesystem, which may differ from Docker storage. Memory comes from [the Docker engine](https://docs.docker.com/reference/cli/docker/system/info/). Accelerator hints cannot confirm that a job will run on the device.

Use `--online` to test direct connections using [TLS 1.2 or newer](https://www.rfc-editor.org/rfc/rfc8996.html) to registry-1.docker.io, ghcr.io and pypi.org. A proxy or the engine may take a different route. Without this option the diagnostic skips these connections. For automation, use `--json`. Exit code 1 means a check failed. Fix the reported problem before starting the assistant.

When building from a private directory, keep the site's existing permissions. [Docker copies file modes](https://docs.docker.com/reference/dockerfile/#copying-from-the-build-context) from the local build context. With `umask 077`, `manage.py` can arrive in the image as a root-owned file with mode `0600`. The service images make their copies of the public application files readable by unprivileged processes. The installer leaves the host files, operator key and site credentials alone. If an older image reports `Permission denied` for `/app/manage.py`, rebuild with a package containing this fix. Keep the service account unprivileged.

## Rehearse the first start

On a disposable Ubuntu machine with uv, Docker and Compose, run the following command from the project root. Leave ports 8000 and 8002 free and allow time for the first image builds.

```sh
uv run --locked --no-dev python -m tools.smoke_hospital
```

The [GitHub-hosted runner](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) runs the same exercise in the **Hospital installation** workflow. It creates a temporary key and a synthetic hospital, checks the worker and versioned storage, signs in as the owner and opens the workshop. It then stops and restarts the services and repeats the checks with the original credentials. The script removes its own project and volumes. Built images can remain on the host. This exercise covers the local CPU configuration. Institutional TLS and medical keys need a separate acceptance test.

```mermaid
flowchart TD
    Q{"Does this hospital already have an AIMER portal?"}
    Q -->|No| P["Standalone portal: accounts, storage and compute"]
    Q -->|Yes| N["Compute node: join the existing portal"]
    P --> R["Review destination and access"]
    N --> R
    R --> F["Prepare only: write private configuration"]
    R --> D["Install: build and start services"]
```

## What each choice changes

| Choice | Choose it when… | What happens on this machine |
| --- | --- | --- |
| Standalone portal | The institution needs its own portal. | Runs accounts, database, catalogue, storage and a worker. The institution operates backups, access, TLS and keys. |
| Compute node | A portal already exists and another machine should process its jobs. | Reads a selected local data folder, makes outbound HTTPS requests and returns job results. The portal owner supplies a worker token. |
| Prepare only | DNS, certificates or Docker are still being prepared. | Writes configuration and credentials outside the checkout. You can inspect them and start later. |
| Install | A Linux container engine and Docker Compose are ready. | Also downloads or builds images and starts services. The first build needs disk space and network access. |

## Standalone portal, step by step

1. Enter the institution name, a short subdomain such as `north-hospital`, the administration domain and two distinct email addresses. The administrator manages institutions. The owner manages this workspace’s team, studies and jobs.
2. Select a new private installation directory outside the repository and outside any existing data mount. Restrict its permissions to operators, including Windows access control lists. It holds the encrypted installer credentials in `credentials.enc`. The data folder is mounted read-only for the worker.
3. For a rehearsal use `localhost` and two different unused ports. For institutional deployment, prepare the configuration, point the administration and hospital names in DNS to the proxy and adapt `ingress.nginx.conf.example` for the institution’s TLS certificate. The portal and gateway bind to loopback. Select a private CA bundle if the worker needs it.
4. Read the summary, then choose the action. Installation migrates PostgreSQL 19, provisions the institution, enables RustFS bucket versioning, starts the catalogue and checks the worker. In the rehearsal, open `http://north-hospital.localhost:8000/workshop/` as owner and `http://localhost:8000/admin/` as administrator if you kept port 8000. Before storing medical records, enroll the institutional keys in `keys/registry.json` for the numeric tenant ID, assign the KMS workload identity and use **Verify medical storage** on a synthetic sample.

Load the Nginx template in the `http` context. For both the portal and the gateway, `/var/log/nginx/aimer-access.log` records the time, configured site, Nginx-generated request ID, method, status, response body size and duration. The format excludes IP addresses, URLs, referrers, cookies and authorization headers. On existing installations, check the effective `access_log` directives, file permissions and rotation. Run `nginx -t` before reloading. Error logs, collectors and archives have separate settings. [Nginx](https://nginx.org/en/docs/http/ngx_http_log_module.html) · [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)

## Retrieve the initial login and back up the key

The installer encrypts the portal passwords and worker token with AES-256-GCM. By default the operator’s key is `~/.aimer/installer.key`. To use a key supplied by your institution, set `AIMER_INSTALLER_KEY_FILE` to the external file containing its 32 raw bytes before starting the installer. The graphical launcher and terminal must use the same key. Keep a restricted backup of the key separate from the installation directory. Recovery requires both.

Docker receives the credentials needed to run each service. Anyone with administrative access to the Docker engine, container exports or host backups can read runtime secrets. Restrict access to all three.

To configure an optional service password, run `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential-set SMTP_PASSWORD`. The terminal prompts privately. Keep ordinary settings such as `FLOWER_ADDRESS` in `settings.env`.

From the repository, run the following command in a private interactive terminal. Replace the example path with the installation directory. Use `owner-password` for the workspace owner or `worker-token` for a compute node.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential admin-password
```

For an installation created with an older release, back up the private installation directory, then run `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north migrate-credentials` before resuming. Migration keeps the existing credentials. If the encryption key is lost, restore it from its separate backup.

## Connect a compute node

Enter the exact HTTPS origin of the hospital’s portal. Verify the hostname with its administrator before entering the worker token. Choose a unique node ID and a local dataset directory dedicated to the approved studies. Its contents are mounted at `/site`. Training datasets belong in `datasets/`, federated manifests in `federation/`. Start the node and check its heartbeat, detected devices and job queue on the owner dashboard. The default worker uses CPU. Using a GPU or NPU requires the correct driver, runtime, device mapping and a compatible training backend.

## Resume, check, stop and back up

After a restart or failure, select **Resume an installation** and the directory containing `hospital.json`. Read the failed stage in the launcher window. Correct the cause and resume from the same directory to reuse the credentials and volumes. The following commands show a Unix example. The GUI can also be started with `uv run --locked python -m tools.install_hospital gui`.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check --medical
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
```

Stopping retains volumes. Back up PostgreSQL, versioned objects, private configuration and key registry. Rehearse restoration with the hospital’s own key custodians. Additional Compose settings belong in the private `compose.local.yaml`. The basic installer provides the portal or the node. Cross-hospital encrypted studies require separate enrollment and reviewer roles. [Key custody](medical-records.md) · [Federation setup](secure-aggregation.md) · [Operations](exploitation.md)

## Back up a stopped site and rehearse recovery

Keep the installation in a private, persistent directory outside the system’s temporary folders. The installer leaves a small `.aimer-mount` file in each local `keys`, `trust` and `data` directory it manages. Keep these files even before the first enrolment. External datasets are left untouched.

If a managed directory disappears, use `status` and `stop`. The incomplete site cannot start or produce a new backup. You can recover the original directory from a verified copy, including `keys/registry.json` if keys have been enrolled. Alternatively, use `restore` as shown below to recover a complete backup into a new directory. This does not require the damaged site. Keep it stopped. An empty folder cannot replace a key registry. Run `validate` and, after restart, `check --medical` before resuming clinical use.

Wait for jobs and federated rounds to finish. Stop all services, including optional ones. Keep them stopped throughout the copy. A [file-level PostgreSQL backup](https://www.postgresql.org/docs/current/backup-file.html) requires a consistent cluster. Use a new private destination outside the checkout, site and external datasets. Docker needs the [Restic 0.20.0 image](https://hub.docker.com/r/restic/restic/tags?name=0.20.0) pinned by digest. Pull it before the maintenance window if needed.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north backup /secure/north-01
```

The encrypted copy includes the private directory, key registry and local persistent Compose volumes. External datasets, the operator key, external key services and images require separate arrangements. A worker alone has no portal volumes. Custom Compose overrides are rejected. The password derives from the operator key. Keep that key in separate custody. Copy the entire backup off the host only after `complete` appears. The installer runs [`restic check --read-data`](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency) before writing this marker and again before recovery. Allow time for a full read.

Use the same software revision, compatible images and operator key. Choose a new directory. Inspect external paths and keep the original offline before running `up`. The two projects share the same hospital identity, worker and ports.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered restore /secure/north-01
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered check
```

Restic verifies the restored files. Recovery creates independent volumes and leaves the original intact. Sign in, open a known record and run `check --medical` with the institution before resuming clinical data handling. If verification fails, keep both sites stopped while investigating. The Ubuntu rehearsal checks a database row and two versions of a synthetic object after recovery.

## Check and stage an update

**For release maintainers.** Protect the GitHub environment `windows-signing` with a `main` deployment rule and review. Bind the Azure federated identity to this repository and environment through [OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure). Grant signing access only to the intended [Microsoft Artifact Signing profile](https://github.com/Azure/artifact-signing-action). Configure `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AIMER_SIGNING_ENDPOINT`, `AIMER_SIGNING_ACCOUNT` and `AIMER_SIGNING_PROFILE` as environment variables in GitHub. Set `AIMER_SIGNING_SUBJECT` at repository level to the exact certificate subject returned by PowerShell. No signing key is stored in the repository. Without this configuration the manual Windows and Linux release cannot complete. Pull requests produce unsigned test builds. A separate job verifies the timestamped launcher and rebuilds the ZIP and its checksum before attestation.

The optional update commands use [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify). Sign in with read access. Only a **Native hospital installers** run manually started on `main` can attest archives. Build macOS separately. Test builds from pull requests are excluded. Review the proposed revision and set `COMMIT` to its full approved hash. Run the first two commands on a connected host. The last command is for offline verification of a transferred archive whose path is in `ARCHIVE`. Provision the [proof and trusted root](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/verifying-attestations-offline) independently.

```sh
./aimer --directory /srv/aimer/north update check
./aimer --directory /srv/aimer/north update fetch "$COMMIT" /secure/delivery-01
./aimer --directory /srv/aimer/north update verify "$COMMIT" "$ARCHIVE" --bundle proof.jsonl --trusted-root trusted_root.jsonl
```

The native installer checks that the proposed commit follows its own commit. From a source checkout, check that relationship yourself. The download must match the repository, workflow, branch and approved commit. Artifacts expire after seven days. The command leaves the verified archive in a new directory. No services restart. Retain the previous package and test restoration before applying the update.

## Schedule update checks

Use the installed native package on a connected site. Run the first command under the account that will run the task, with read access through GitHub CLI. It prints a JSON report. The second command also downloads a newer build to a private cache outside the application, the site and any datasets. Neither command stops services or runs a downloaded installer.

```sh
/opt/aimer/aimer --directory /srv/aimer/north update sync
/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

Look for `current` or `available`. With a cache, `staged` means a new archive passed [verification](https://cli.github.com/manual/gh_attestation_verify). `cached` means the previous download passed verification again. On Windows the publisher must also match. Resolve `archive` relative to the cache. Review `approved_commit` before using `update apply`. A failure exits with code 1. Check the task logs and cache space. The command keeps older versions and refuses offline sites.

Adapt the paths and choose one scheduler. This [Windows example](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/register-scheduledtask) registers a daily task at 06:00 for the current user. Check the sign-in conditions and task history. Remove it in Task Scheduler when you retire the site.

Limit access to `C:\Private` to the operator. Save the first block as `C:\Private\aimer-sync.ps1` and follow your site's script signing policy. It [captures standard output and errors](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_redirection?view=powershell-5.1) in `aimer-sync.log`, replacing the previous report each time the command runs, and returns the installer exit code. Read the JSON or failure details in this private file. After a successful switch, update the executable and site paths in the script and re-sign it if required.

```powershell
$ErrorActionPreference = 'Continue'
& 'C:\AIMER\aimer.exe' --directory 'C:\Sites\north' update sync --cache 'C:\Private\aimer-updates' 2>&1 | Out-File -LiteralPath 'C:\Private\aimer-sync.log' -Encoding utf8 -ErrorAction Stop
if ($null -eq $LASTEXITCODE) { exit 1 }
exit $LASTEXITCODE
```

Test the script, then register the task in PowerShell.

```powershell
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument '-NoProfile -NonInteractive -File "C:\Private\aimer-sync.ps1"'
$trigger = New-ScheduledTaskTrigger -Daily -At 6am
Register-ScheduledTask -TaskName 'AIMER-North-Updates' -Action $action -Trigger $trigger
```

On Linux, save the two files below for a [systemd user timer](https://man7.org/linux/man-pages/man5/systemd.timer.5.html). Run `systemctl --user daemon-reload` then `systemctl --user enable --now aimer-sync.timer`. Check `journalctl --user -u aimer-sync.service`. The user manager must be running. Stop scheduling with `systemctl --user disable --now aimer-sync.timer`. After a successful switch, point the task at the new executable and site. After editing the service, run `systemctl --user daemon-reload` again and check the next run.

```ini
# ~/.config/systemd/user/aimer-sync.service
[Service]
Type=oneshot
ExecStart=/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

```ini
# ~/.config/systemd/user/aimer-sync.timer
[Timer]
OnCalendar=*-*-* 06:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

## Switch during a maintenance window

Use the current native installer on a connected host. Finish jobs and federated rounds, block access from users and remote workers, then run `stop`. The `--maintenance` flag confirms that you did this. It cannot isolate the network. Keep the site isolated until you accept the result. Choose a new private directory with room for an archive, a backup and a second set of volumes. For a portal with enrolled keys, add `--medical`.

```sh
./aimer --directory /srv/aimer/north update apply "$COMMIT" "$ARCHIVE" /secure/upgrade-01 --maintenance
```

The installer rechecks the approved revision and signature, backs up the stopped site, restores a separate project, then runs `validate`, `up` and `check` with the new executable. If startup or checks fail, it restarts the original only after confirming that the candidate stopped. Preparation errors leave the original stopped. After an interruption inspect both projects before starting either one.

On success use `/secure/upgrade-01/aimer/aimer` and `--directory /secure/upgrade-01/site`. Keep the old site stopped. Check sign-in and a known record before restoring traffic. Once writes resume, switching to the old volumes would discard later changes.

## Inspect an interrupted switch

Keep traffic blocked. Use the original site directory and the destination passed to `update apply`. From the backup step onwards, the installer records each phase in `handover.json` in the private upgrade directory. The report compares the last checkpoint with Docker activity on the two projects. It needs no GitHub connection and starts no services. On Linux the installer [flushes the parent directory](https://man7.org/linux/man-pages/man2/fsync.2.html) after replacing the file. If the filesystem cannot do this, check both projects manually after a host crash.

```sh
./aimer --directory /srv/aimer/north update status /secure/upgrade-01
```

`candidate_checked` means the new site passed its checks. `original_checked` means the upgrade failed and the original site passed its restart checks. Exit code 0 means the observed activity matches one of these outcomes. Even one running container counts as `active`. Test sign-in and a sample record before restoring access.

Exit code 2 means the switch is incomplete, a state is unknown or activity conflicts with the checkpoint. Exit code 1 indicates an unreadable or invalid record or site. Keep both projects isolated, inspect their containers and volume use, and establish which copy received the last writes. Never restart a second copy on the strength of the checkpoint alone. The Ubuntu rehearsal exercises this sequence with a single checkout. Release signature verification is separate.

## Start without downloading Docker images on site

Use the same verified installer, mode and Linux architecture on both hosts. On a connected test host, start a synthetic site with standard settings and run the first command. Transfer the resulting folder and installer to the isolated host. Send the printed SHA-256 separately over a trusted channel. On the destination choose **Prepare only** for a new site, set `SHA256` to that value and run the remaining commands.

```sh
./aimer --directory /srv/aimer/demo offline export /secure/transfer
./aimer --directory /srv/aimer/north offline import /media/transfer --sha256 "$SHA256"
./aimer --directory /srv/aimer/north up
```

The kit contains [Docker images](https://docs.docker.com/reference/cli/docker/image/save/) and a manifest. Credentials and volumes stay on the original host. Before [loading](https://docs.docker.com/reference/cli/docker/image/load/) the images, the installer checks the manifest, archive, revision, architecture and service list. Compose then uses local images without building or pulling. Provision Docker and Compose separately, as well as Restic for backups and optional models. Keep the matching installer and images for recovery. On a replacement host or after image cleanup, repeat `offline import` with the same kit and independent checksum while the site is stopped. This restores missing image tags and keeps the existing registration. Online updates are disabled for this mode. The local portal can run in isolation. A separate worker still needs its portal.

## Maintain or remove a site

Open a terminal in the unpacked package. The menu groups service status, configuration checks, restart, backup, restoration and update discovery. The session log keeps the last 20 actions in memory with their UTC time and outcome. Docker and the installer may print additional diagnostics in the terminal.

```sh
./aimer --directory /srv/aimer/north maintenance --language en
```

Before removal, finish jobs and stop services. Choose **Uninstall stopped services**. Confirm the exact project ID displayed in the menu. By default [Compose removes containers and networks](https://docs.docker.com/reference/cli/docker/compose/down/) and retains the volumes. Use `up` with the original directory to start again. The second choice deletes the project volumes after a new verified backup. A failed backup cancels deletion. Private files, external data, keys and images remain in both cases. After deleting volumes, restore into a new directory before restarting.

<a id="local-inference"></a>

## Local generation and private semantic search

MedGemma ranks catalogue evidence. BGE-M3 finds passages with a similar meaning in a private knowledge base. You can enable either feature on your institutional Ollama server. Set `OLLAMA_URL` for Knowledge and `WORKSPACE_EMBEDDING_URL` for the portal, according to which feature you need. If the services share a Compose network with Ollama, they can use `http://ollama:11434`. Allow disk space and memory for the models you install.

**Workshop deployed from the repository root.** Use the same Compose project and environment file for all four commands. Pull the models you need into Ollama’s volume, then recreate the services to apply the settings.

```sh
docker compose --profile local-generation up -d ollama
docker compose exec ollama ollama pull medgemma2:26b
docker compose exec ollama ollama pull bge-m3:567m
docker compose up -d --force-recreate knowledge portal
```

**Standalone hospital with its own Ollama.** Set the URL for each feature you need in the hospital’s `settings.env`. Run the following from the repository, replacing `/srv/aimer/north` with the installation directory. The installer starts Ollama in the hospital project and downloads the named models into its volume. You can pass just one model tag.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference install medgemma2:26b bge-m3:567m
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
```

**Hospital using a separate institutional Ollama server.** Install the models in the project that runs Ollama. In the hospital’s `compose.local.yaml`, attach the services that need Ollama to its private inference network. Keep the catalogue database, Qdrant and Neo4j on the hospital’s own network. With the host Knowledge override and the project name `aimer`, the inference network is `aimer_inference`. Use the hospital installer’s **up** action to apply the settings.

### Check startup and repeat a cold search

The catalogue can serve papers as soon as its API is ready, even while the model is loading. For a standalone hospital, the first command below reads the generation status from its Knowledge container. Run the second after migrations and after enabling embeddings to index existing private sources.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference sync-embeddings
```

For a cold test on a test or maintenance instance, sign in, open **Scientific catalogue**, restart the institution’s Ollama service and verify that `ollama ps` initially lists no loaded model. Submit *ulcers on colonoscopy*, using segmentation, 2D and masks, with an empty public-discovery field. Record the time to the bibliography and the time to the final synthesis separately. A study of polyps alone does not substantiate a recommendation for ulcers.

If `warming` persists, inspect the Knowledge and Ollama logs for the services in the corresponding Compose projects. Check the installed model tags on the Ollama server and confirm that the consuming services can reach it. On memory-constrained CPU hosts `OLLAMA_CPU_REPACK=0` can reduce startup overhead. Apply it by recreating the Ollama service. With `OLLAMA_PRELOAD=0`, loading happens on demand. A portal request has a 45-second HTTP timeout. Background ranking with a resident model can continue for up to 90 seconds across short polls. Synchronous clients have a 40-second ranking budget. Wall-clock time from the first click also includes loading the model. [Routing and response fields](knowledge.md)
