"""Install and operate an AIMER hospital with Docker Compose from a repository checkout."""

import argparse
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager, nullcontext
from getpass import getpass
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit

vault = import_module(
    f"{__package__}.hospital_credentials" if __package__ else "hospital_credentials"
)
doctor = import_module(f"{__package__}.hospital_doctor" if __package__ else "hospital_doctor")
build = import_module(f"{__package__}.hospital_build" if __package__ else "hospital_build")
recovery = import_module(f"{__package__}.hospital_recovery" if __package__ else "hospital_recovery")
updates = import_module(f"{__package__}.hospital_updates" if __package__ else "hospital_updates")
offline = import_module(f"{__package__}.hospital_offline" if __package__ else "hospital_offline")
maintenance = import_module(
    f"{__package__}.hospital_maintenance" if __package__ else "hospital_maintenance"
)
FROZEN = getattr(sys, "frozen", False)
INSTALLER_ROOT = (
    Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parents[1]
)
ROOT = INSTALLER_ROOT / "app" if FROZEN else INSTALLER_ROOT
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
CONFIG = "hospital.json"


class InputError(ValueError):
    """An input problem that the graphical installer can localize and focus."""

    def __init__(self, field, code, message):
        super().__init__(message)
        self.field = field
        self.code = code


def hostname(value, field="domain"):
    domain = value.lower()
    if len(domain) > 253 or not all(re.fullmatch(LABEL, label) for label in domain.split(".")):
        raise InputError(
            field, "invalidHost", "Use a DNS hostname without a port, path or credentials"
        )
    return domain


def configuration(args):
    site = args.site
    if (
        not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", site)
        or len(site) > 50
        or site in {"public", "www", "information-schema"}
        or site.startswith("pg-")
    ):
        raise InputError(
            "site",
            "invalidSite",
            "Use a non-reserved hospital label of up to 50 lowercase letters, digits and hyphens",
        )
    node = args.node_id or f"node-{secrets.token_hex(4)}"
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", node):
        raise InputError(
            "node_id",
            "invalidNode",
            "Use a node ID of up to 48 lowercase letters, digits, hyphens and underscores",
        )
    config = {
        "mode": args.command,
        "site": site,
        "node": node,
        "project": f"aimer-{site}-{secrets.token_hex(4)}",
    }
    if args.data_dir:
        data = args.data_dir.resolve()
        if not data.is_dir():
            raise InputError(
                "data_dir", "invalidData", "The dataset mount must be an existing directory"
            )
        config["data"] = str(data)
    if args.command == "node":
        try:
            url = urlsplit(args.portal)
            port = url.port
        except ValueError as exc:
            raise InputError("portal", "invalidPortal", "Invalid HTTPS origin or port") from exc
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.password is not None
            or url.path not in ("", "/")
            or url.query
            or url.fragment
            or port == 0
            or "." not in url.hostname
            or hostname(url.hostname, "portal").split(".", 1)[0] != site
        ):
            raise InputError(
                "portal",
                "invalidPortal",
                "Supply the HTTPS origin of this hospital's tenant subdomain",
            )
        config.update(host=url.hostname, portal=url.geturl().rstrip("/"))
    else:
        domain = hostname(args.domain)
        if domain != "localhost" and "." not in domain:
            raise InputError(
                "domain", "invalidHost", "Use localhost or a fully qualified institutional domain"
            )
        host = hostname(f"{site}.{domain}")
        if not args.name.strip() or len(args.name) > 100 or not args.name.isprintable():
            raise InputError(
                "name", "invalidName", "Supply a printable hospital name of 1 to 100 characters"
            )
        emails = (args.admin_email, args.owner_email)
        if (
            any(not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) for email in emails)
            or emails[0].casefold() == emails[1].casefold()
        ):
            raise InputError(
                "owner_email",
                "invalidEmails",
                "Supply distinct administrator and hospital owner email addresses",
            )
        if (
            not all(1 <= port <= 65535 for port in (args.port, args.gateway_port))
            or args.port == args.gateway_port
        ):
            raise InputError(
                "gateway_port",
                "invalidPorts",
                "Portal and gateway require distinct TCP ports from 1 to 65535",
            )
        config.update(
            domain=domain,
            host=host,
            name=args.name,
            admin=args.admin_email,
            owner=args.owner_email,
            port=args.port,
            gateway_port=args.gateway_port,
        )
    return config


def write_private(path, value):
    with open(path, "x", encoding="utf-8", newline="\n", opener=private_opener) as output:
        output.write(value)


def private_opener(path, flags):
    return os.open(path, flags, 0o600)


def configure(state, args, *, supplied_token=None):
    state = state.expanduser().resolve()
    if state.is_relative_to(INSTALLER_ROOT):
        raise InputError(
            "directory",
            "outside",
            "Choose a private installation directory outside the Docker build context",
        )
    if state.exists():
        raise InputError(
            "directory", "exists", f"{state} already exists. Use up to resume its installation"
        )
    config = configuration(args)
    if "data" in config and state.is_relative_to(config["data"]):
        raise InputError(
            "data_dir", "overlap", "Keep the installation credentials outside the dataset mount"
        )
    vault.check_key_location(state, config)
    token = secrets.token_hex(32)
    if args.command == "node":
        token = supplied_token
        if token is None:
            token = (
                args.token_file.read_text(encoding="utf-8").strip()
                if args.token_file
                else getpass("Hospital worker token: ")
            )
        if not re.fullmatch(r"[!-~]{1,2048}", token):
            raise InputError(
                "token",
                "invalidToken",
                "Supply the bearer token issued by the portal administrator",
            )
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=state.parent) as tmp:
        # Publish only a complete configuration. A failed or concurrent attempt cannot rotate keys.
        staging = Path(tmp) / "installation"
        staging.mkdir(mode=0o700)
        for folder in ("trust", "data"):
            (staging / folder).mkdir(mode=0o700)
        if args.ca_file:
            if (
                args.ca_file.suffix.lower() == ".key"
                or args.ca_file.resolve() == vault.key_path().resolve()
            ):
                raise InputError("ca_file", "invalidCA", "Select a public CA certificate")
            try:
                pem = args.ca_file.read_bytes()
                if b"PRIVATE KEY-----" in pem:
                    raise ValueError("A CA bundle must contain only public certificates")
                ssl.create_default_context(cadata=pem.decode("ascii"))
            except (OSError, ValueError) as exc:
                raise InputError("ca_file", "invalidCA", "Select a public PEM CA bundle") from exc
            (staging / "trust" / "ca.pem").write_bytes(pem)
        credentials = {"worker-token": token}
        values = {"WORKER_MAX_JOBS": "8", "WORKER_MIN_FREE_MIB": "512"}
        if args.command == "standalone":
            (staging / "keys").mkdir(mode=0o700)
            for name in ("admin-password", "owner-password"):
                credentials[name] = secrets.token_urlsafe(32)
            for name in (*vault.SERVICE_KEYS, *vault.RUNTIME_KEYS):
                credentials[name] = secrets.token_hex(10 if name == "RUSTFS_ACCESS_KEY" else 32)
            values["LITERATURE_LIVE"] = "0"
            if not local_domain(config):
                proxy = (ROOT / "deploy/hospital/nginx.conf.example").read_text(encoding="utf-8")
                for key in ("domain", "site", "port", "gateway_port"):
                    proxy = proxy.replace("{" + key + "}", str(config[key]))
                write_private(staging / "ingress.nginx.conf.example", proxy)
        write_private(
            staging / "settings.env", "".join(f"{key}={value}\n" for key, value in values.items())
        )
        recovery.check_mounts(staging, config, preserve=True)
        vault.seal(staging, config, credentials, create_key=True)
        write_private(staging / CONFIG, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        # A Windows file scanner can briefly hold a newly written certificate open.
        for attempt in range(5):
            try:
                staging.rename(state)
                break
            except PermissionError as exc:
                if (
                    getattr(exc, "winerror", None) not in (5, 32, 33)
                    or state.exists()
                    or attempt == 4
                ):
                    raise
                time.sleep(0.1 * (attempt + 1))
    print(
        f"Configuration saved in {state}. Use up to resume with the same credentials.", flush=True
    )


def local_domain(config):
    return config["domain"] == "localhost" or config["domain"].endswith(".localhost")


def workshop_url(config):
    if config["mode"] == "node":
        origin = config["portal"]
    elif local_domain(config):
        origin = f"http://{config['host']}:{config['port']}"
    else:
        origin = f"https://{config['host']}"
    return origin + "/workshop/"


def compose(state, config):
    files: list[str] = []
    credentials = vault.credentials(state, config)
    if vault.split_environment(state / "settings.env")[1]:
        raise ValueError("Run migrate-credentials to protect settings.env before starting Compose")
    if config["mode"] == "standalone" and not set(vault.RUNTIME_KEYS).issubset(credentials):
        with exclusive_change(state, "credentials-upgrade.lock"):
            credentials = vault.credentials(state, config)
            for name in vault.RUNTIME_KEYS:
                if name not in credentials:
                    credentials[name] = secrets.token_hex(32)
            vault.seal(state, config, credentials)
    env = {
        **{
            k: v
            for k, v in credentials.items()
            if k in vault.OPTIONAL_SETTINGS and k not in vault.RETIRED_KEYS
        },
        "AIMER_SITE_WORKER_TOKEN": credentials["worker-token"],
        "SITE_STATE": state.as_posix(),
        "SITE_PROJECT": config["project"],
        "SITE_HOST": config["host"],
        "SITE_SCHEMA": config["site"].replace("-", "_"),
        "SITE_NODE": config["node"],
        "SITE_DATA": Path(config.get("data", state / "data")).as_posix(),
        "SITE_CA": "/trust/ca.pem" if (state / "trust" / "ca.pem").is_file() else "",
    }
    if config["mode"] == "standalone":
        files.extend(
            ("compose.storage.yaml", "compose.knowledge.yaml", "deploy/hospital/standalone.yaml")
        )
        local = local_domain(config)
        # Inspecting or stopping a damaged site must not require its bind sources.
        portal_user = "65532:65532"
        if sys.platform == "linux" and (state / "keys").is_dir():
            owner = (state / "keys").stat()
            if owner.st_uid > 0:
                portal_user = f"{owner.st_uid}:{owner.st_gid}"
        origin = "https://" + config["host"]
        env.update({k: credentials[k] for k in vault.SERVICE_KEYS})
        env.update(
            SITE_PORTAL_USER=portal_user,
            AIMER_SITE_WORKER_MAP=json.dumps({env["SITE_SCHEMA"]: credentials["worker-token"]}),
            AIMER_SITE_ADMIN_PASSWORD=credentials["admin-password"],
            AIMER_SITE_OWNER_PASSWORD=credentials["owner-password"],
            SITE_DOMAIN=config["domain"],
            SITE_PORT=str(config["port"]),
            SITE_GATEWAY_PORT=str(config["gateway_port"]),
            SITE_TRUST_PROXY="0" if local else "1",
            SITE_PORTAL_URL="http://portal:8000" if local else origin,
            SITE_GATEWAY_URL="http://object-gateway:8000" if local else origin,
            AIMER_KNOWLEDGE_IMAGE=config["project"] + "-knowledge",
        )
    else:
        env["SITE_PORTAL_URL"] = config["portal"]
    files.append("deploy/hospital/node.yaml")
    override = state / "compose.local.yaml"
    if override.is_file():
        files.append(str(override))
    # Compose gives shell variables precedence over --env-file. Isolate each hospital's settings.
    parameters = set()
    cmd = [
        "docker",
        "compose",
        "--project-directory",
        str(ROOT),
        "--env-file",
        str(state / "settings.env"),
        "--project-name",
        config["project"],
    ]
    for name in files:
        path = ROOT / name
        parameters.update(re.findall(r"\$\{([A-Z][A-Z_0-9]*)", path.read_text(encoding="utf-8")))
        cmd.extend(("-f", str(path)))
    inherited = {
        key: value
        for key, value in os.environ.items()
        if key not in parameters
        and key != build.CA_FILE
        and not key.startswith(("COMPOSE_", "AIMER_SITE_"))
    }

    using_cache = (state / offline.MANIFEST).exists()
    cached_file = state / offline.OVERRIDE
    if using_cache != cached_file.exists() or (using_cache and override.is_file()):
        raise ValueError("Incomplete offline import or conflicting Compose override")

    def run(*parts, capture=False):
        if using_cache and parts[0] == "up":
            parts = ("up", "--pull", "never", "--no-build", *parts[1:])
        if capture:
            return subprocess.check_output([*cmd, *parts], env=inherited | env)
        options = build.build_options(parts[1:]) if parts[0] == "build" else nullcontext([])
        with options as extra:
            subprocess.run([*cmd, *extra, *parts], env=inherited | env, check=True)
        return None

    if using_cache:
        manifest = json.loads((state / offline.MANIFEST).read_bytes())
        expected = offline.validate(
            manifest, offline.tree(INSTALLER_ROOT, FROZEN), offline.services(run, config)
        )
        if json.loads(cached_file.read_bytes()) != expected:
            raise ValueError("The offline image configuration changed")
        cmd.extend(("-f", str(cached_file)))

    return run


@contextmanager
def exclusive_change(state, filename="installer.lock"):
    # The OS releases the lock even if the installer is interrupted.
    with open(state / filename, "a+b", opener=private_opener) as stream:
        try:
            if sys.platform == "win32":
                import msvcrt

                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Another installer is already changing this installation") from exc
        yield


def operate(state, action, medical=False, progress=lambda stage: None):
    lock = exclusive_change(state) if action in {"up", "stop"} else nullcontext()
    with lock:
        run_operation(state, action, medical, progress)


def inference(state, action, models=()):
    config = json.loads((state / CONFIG).read_text(encoding="utf-8"))
    if config["mode"] != "standalone":
        raise ValueError("Run inference operations on the standalone portal host")
    with exclusive_change(state) if action != "status" else nullcontext():
        run = compose(state, config)
        if action == "install":
            run("--profile", "local-generation", "up", "-d", "--wait", "ollama")
            for model in models:
                run("exec", "-T", "ollama", "ollama", "pull", model)
        elif action == "status":
            run(
                "exec",
                "-T",
                "knowledge",
                "python",
                "-c",
                "import httpx; r = httpx.get('http://127.0.0.1:8010/generation/status'); "
                "r.raise_for_status(); print(r.json())",
            )
        elif action == "sync-embeddings":
            run("exec", "-T", "portal", "python", "manage.py", "sync_workspace_knowledge")


def run_operation(state, action, medical, progress):
    config = json.loads((state / CONFIG).read_text(encoding="utf-8"))
    standalone = config["mode"] == "standalone"
    if medical and not standalone:
        raise ValueError("Run the medical key check on the standalone portal host")
    if action not in {"stop", "status"}:
        recovery.check_mounts(state, config, preserve=action == "up")
    run = compose(state, config)
    if action == "status":
        run("ps", "--all")
        return
    if action == "stop":
        run("stop")
        return
    progress("docker")
    run("config", "--quiet")
    if action == "validate":
        return
    if action == "up":
        engine = subprocess.run(
            ["docker", "info", "--format", "{{.OSType}}"],
            check=True,
            capture_output=True,
            text=True,
        )
        if engine.stdout.strip() != "linux":
            raise ValueError("Select a Docker engine running Linux containers")
        progress("build")
        if (state / offline.MANIFEST).exists():
            offline.check_images(json.loads((state / offline.MANIFEST).read_bytes()))
        else:
            run("build", *(["portal", "knowledge", "pdf-parser"] if standalone else []), "worker")
        if standalone:
            progress("storage")
            run("up", "-d", "--wait", "--wait-timeout", "120", "postgres", "rustfs")
            run("run", "--rm", "--no-deps", "-T", "portal-db-roles")
            bootstrap = ["run", "--rm", "--no-deps", "-T", "bootstrap", "python", "manage.py"]
            progress("migrate")
            run(*bootstrap, "migrate_schemas", "--noinput")
            progress("hospital")
            run(
                *bootstrap,
                "initialize_workshop",
                "--email",
                config["admin"],
                "--admin-password-file",
                "/run/secrets/admin_password",
                "--hospital",
                config["site"],
                "--hospital-name",
                config["name"],
                "--owner-email",
                config["owner"],
                "--owner-password-file",
                "/run/secrets/owner_password",
            )
            progress("services")
            run(
                "up",
                "-d",
                "--wait",
                "--wait-timeout",
                "900",
                "portal",
                "object-gateway",
                "knowledge",
                "knowledge-graph-index",
            )
        progress("connect")
        run(
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "worker",
            "python",
            "-m",
            "workshop_ml.worker",
            "--probe",
        )
        progress("worker")
        run("up", "-d", "worker")
    progress("verify")
    run("exec", "-T", "worker", "python", "-m", "workshop_ml.worker", "--check")
    if standalone:
        if medical:
            progress("keys")
        run(
            "exec",
            "-T",
            "portal",
            "python",
            "manage.py",
            "check_hospital",
            config["site"],
            *(["--medical"] if medical else []),
        )
        print(f"Hospital workshop: {workshop_url(config)}")
        if not medical:
            print(
                "Enroll the hospital's KMS keys and run check --medical before using medical records."
            )


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv == ["gui"]:
        module = f"{__package__}.hospital_wizard" if __package__ else "hospital_wizard"
        import_module(module).launch(configure, operate, workshop_url, software=INSTALLER_ROOT)
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.epilog = (
        "Run without arguments or with gui to open the graphical installation assistant."
    )
    parser.add_argument(
        "--directory",
        type=Path,
        required=True,
        help="Private installation directory outside the checkout",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    doctor.arguments(commands)
    recovery.arguments(commands)
    updates.arguments(commands)
    offline.arguments(commands)
    maintenance.arguments(commands)
    portal = commands.add_parser(
        "standalone", help="Install an independent hospital portal and local worker"
    )
    node = commands.add_parser("node", help="Connect a hospital worker to an existing HTTPS portal")
    for command in (portal, node):
        command.add_argument("--site", required=True, help="Hospital subdomain label")
        command.add_argument(
            "--node-id", help="Stable local compute node name (default: generate one)"
        )
        command.add_argument(
            "--data-dir", type=Path, help="Existing read-only dataset and model directory"
        )
        command.add_argument("--ca-file", type=Path, help="Trusted PEM CA bundle for the worker")
        command.add_argument(
            "--configure-only",
            action="store_true",
            help="Prepare configuration without starting Docker",
        )
    portal.add_argument(
        "--domain", required=True, help="Public administration domain, or localhost for a rehearsal"
    )
    portal.add_argument("--name", required=True, help="Hospital display name")
    portal.add_argument("--admin-email", required=True)
    portal.add_argument("--owner-email", required=True)
    portal.add_argument("--port", type=int, default=8000, help="Loopback portal port")
    portal.add_argument(
        "--gateway-port", type=int, default=8002, help="Loopback object gateway port"
    )
    node.add_argument("--portal", required=True, help="HTTPS origin of the hospital subdomain")
    node.add_argument(
        "--token-file", type=Path, help="File containing the hospital token (default: prompt)"
    )
    commands.add_parser(
        "migrate-credentials",
        help="Encrypt and verify existing credentials, then remove the plaintext originals",
    )
    credential = commands.add_parser(
        "credential", help="Display one initial credential in an interactive terminal"
    )
    credential.add_argument("name", choices=("worker-token", "admin-password", "owner-password"))
    setting = commands.add_parser(
        "credential-set",
        help="Set an optional Compose credential using a hidden prompt (empty clears it)",
    )
    setting.add_argument("name", choices=sorted(vault.OPTIONAL_SETTINGS - vault.RETIRED_KEYS))
    commands.add_parser("up", help="Start, resume or upgrade this installation")
    commands.add_parser(
        "validate", help="Validate the prepared Compose configuration without starting services"
    )
    commands.add_parser("status", help="Show the installation's Compose services")
    local = commands.add_parser(
        "inference", help="Manage local inference for this hospital"
    ).add_subparsers(dest="operation", required=True)
    local.add_parser(
        "install", help="Start hospital Ollama and pull the selected models"
    ).add_argument("models", nargs="+", metavar="MODEL")
    local.add_parser("status", help="Read generation readiness from hospital Knowledge")
    local.add_parser("sync-embeddings", help="Backfill the hospital portal's knowledge bases")
    commands.add_parser("stop", help="Stop this installation and retain its data")
    commands.add_parser("check", help="Verify the live hospital installation").add_argument(
        "--medical", action="store_true", help="Exercise the institutional KMS with synthetic data"
    )
    args = parser.parse_args(argv)
    state = args.directory.expanduser().resolve()
    try:
        if args.command == "doctor":
            doctor.report(state, INSTALLER_ROOT, args)
        elif args.command == "maintenance":
            maintenance.menu(state, args.language, sys.modules[__name__])
        elif args.command == "uninstall":
            maintenance.uninstall(
                state, args.confirm_project, args.backup_and_remove_volumes, sys.modules[__name__]
            )
        elif args.command == "offline":
            with exclusive_change(state):
                offline.operate(args, state, sys.modules[__name__])
        elif args.command == "update":
            updates.operate(args, state, INSTALLER_ROOT, FROZEN, sys.modules[__name__])
        elif args.command in ("backup", "restore"):
            repo = args.repository.expanduser().resolve()
            recovery.separate_paths(state, repo, INSTALLER_ROOT)
            if args.command == "backup":
                with exclusive_change(state):
                    recovery.backup(state, repo, vault)
            else:
                recovery.restore(state, repo, vault)
        elif args.command in ("standalone", "node"):
            configure(state, args)
            if not args.configure_only:
                operate(state, "up")
        elif args.command == "inference":
            inference(state, args.operation, getattr(args, "models", ()))
        elif args.command == "migrate-credentials":
            with exclusive_change(state):
                vault.migrate(state, json.loads((state / CONFIG).read_text(encoding="utf-8")))
            print("Migration complete. The encrypted credentials are ready.")
        elif args.command == "credential-set":
            if not sys.stdin.isatty():
                raise ValueError("Set credentials in an interactive terminal")
            with exclusive_change(state):
                config = json.loads((state / CONFIG).read_text(encoding="utf-8"))
                credentials = vault.credentials(state, config)
                value = getpass(f"{args.name} (empty to remove): ")
                if value:
                    credentials[args.name] = value
                else:
                    credentials.pop(args.name, None)
                vault.seal(state, config, credentials)
        elif args.command == "credential":
            if not sys.stdout.isatty():
                raise ValueError("Read credentials in an interactive terminal")
            config = json.loads((state / CONFIG).read_text(encoding="utf-8"))
            credentials = vault.credentials(state, config)
            if args.name not in credentials:
                raise ValueError("This credential is not available in node mode")
            print(credentials[args.name])
        else:
            operate(state, args.command, getattr(args, "medical", False))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Installation error: {error}\n")


if __name__ == "__main__":
    main()
