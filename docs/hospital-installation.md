# Install the workshop at a hospital

**English** · [Français](fr/hospital-installation.md) · [Nederlands](nl/hospital-installation.md) · [Deutsch](de/hospital-installation.md)

The hospital IT team runs the installer. If you have been invited to use an existing portal, open the institution address in your invitation instead. Windows users open `install-hospital.cmd`. On macOS or Linux, run `./install-hospital.command` from the repository. The assistant opens in your local browser. Leave its terminal open and use the language selector to choose English, French, Dutch or German.

The browser assistant can access the operator’s home directory by default. To use dedicated volumes, set `AIMER_INSTALLER_ROOTS` before starting the launcher. List existing absolute directories, separated by `;` on Windows or `:` on Linux and macOS. This list also limits manually entered paths.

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
