"""Local operator menu. Retain only action names, times and outcomes for this session."""

import json
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

LANGUAGES = ("en", "fr", "nl", "de")
ACTIONS = {
    "status": ("Service status", "État des services", "Status van diensten", "Dienststatus"),
    "validate": (
        "Validate configuration",
        "Valider la configuration",
        "Configuratie controleren",
        "Konfiguration prüfen",
    ),
    "check": ("Check the site", "Vérifier le site", "Installatie testen", "Installation testen"),
    "up": (
        "Start or resume",
        "Démarrer ou reprendre",
        "Starten of hervatten",
        "Starten oder fortsetzen",
    ),
    "stop": ("Stop services", "Arrêter les services", "Diensten stoppen", "Dienste stoppen"),
    "backup": (
        "Back up a stopped site",
        "Sauvegarder le site arrêté",
        "Gestopte installatie kopiëren",
        "Angehaltene Installation sichern",
    ),
    "restore": (
        "Restore a separate copy",
        "Restaurer une copie distincte",
        "Aparte kopie herstellen",
        "Separate Kopie wiederherstellen",
    ),
    "update": (
        "Check for updates",
        "Rechercher une mise à jour",
        "Updates zoeken",
        "Nach Updates suchen",
    ),
    "history": ("Session log", "Journal de la session", "Sessielogboek", "Sitzungsprotokoll"),
    "uninstall": (
        "Uninstall stopped services",
        "Désinstaller les services arrêtés",
        "Gestopte diensten verwijderen",
        "Angehaltene Dienste entfernen",
    ),
}
PROMPTS = {
    "quit": ("Exit", "Quitter", "Afsluiten", "Beenden"),
    "new": (
        "New private folder",
        "Nouveau dossier privé",
        "Nieuwe privémap",
        "Neues privates Verzeichnis",
    ),
    "backup": ("Backup folder", "Dossier de sauvegarde", "Back-upmap", "Sicherungsverzeichnis"),
    "failure": ("Failed", "Échec", "Mislukt", "Fehlgeschlagen"),
    "success": ("Done", "Terminé", "Voltooid", "Erledigt"),
    "confirm": (
        "Type the project ID to confirm",
        "Saisissez l’identifiant du projet pour confirmer",
        "Typ de project-ID ter bevestiging",
        "Projekt-ID zur Bestätigung eingeben",
    ),
    "keep": ("Keep volumes", "Conserver les volumes", "Volumes behouden", "Volumes behalten"),
    "remove": (
        "Back up, verify and delete volumes",
        "Sauvegarder, vérifier et supprimer les volumes",
        "Back-up maken, controleren en volumes wissen",
        "Sichern, prüfen und Volumes löschen",
    ),
    "cancel": ("Cancelled", "Annulé", "Geannuleerd", "Abgebrochen"),
}


def arguments(commands):
    menu = commands.add_parser("maintenance", help="Open the interactive site maintenance menu")
    menu.add_argument("--language", choices=LANGUAGES, default="en")
    remove = commands.add_parser(
        "uninstall", help="Remove stopped services and retain volumes by default"
    )
    remove.add_argument(
        "--confirm-project", required=True, help="Exact project ID from hospital.json"
    )
    remove.add_argument("--backup-and-remove-volumes", type=Path, metavar="NEW_BACKUP_DIRECTORY")


def uninstall(state, project, backup, installer):
    with installer.exclusive_change(state):
        config = json.loads((state / installer.CONFIG).read_text(encoding="utf-8"))
        if project != config["project"]:
            raise ValueError("Project confirmation does not match this installation")
        installer.vault.credentials(state, config)
        recovery = installer.recovery
        if (state / "compose.local.yaml").exists():
            raise ValueError("Custom Compose installations need a site-specific removal plan")
        recovery.stopped(project, [])
        run = installer.compose(state, config)
        args = ["--profile", "*", "down"]
        if backup is not None:
            repo = backup.expanduser().resolve()
            recovery.separate_paths(state, repo, installer.INSTALLER_ROOT)
            recovery.backup(state, repo, installer.vault)
            recovery.source_volumes(config)
            args.append("--volumes")
        run(*args)
    print("Private installation files, keys, external datasets and images retained.")


def menu(state, language, installer):
    project = json.loads((state / installer.CONFIG).read_text(encoding="utf-8"))["project"]
    index = LANGUAGES.index(language)
    text = {key: values[index] for key, values in PROMPTS.items()}
    choices = {str(i): action for i, action in enumerate(ACTIONS, 1)}
    log: deque[str] = deque(maxlen=20)

    def ask(key):
        value = input(text[key] + " > ").strip()
        if not value:
            raise ValueError(text["cancel"])
        return value

    def execute(action):
        command = [action]
        directory = str(state)
        if action == "backup":
            command.append(ask("new"))
        if action == "restore":
            command.append(ask("backup"))
            directory = ask("new")
        if action == "update":
            command.append("check")
        if action == "uninstall":
            print(f"1  {text['keep']}\n2  {text['remove']}")
            option = input("> ").strip()
            if option not in {"1", "2"}:
                raise ValueError(text["cancel"])
            command.extend(["--confirm-project", ask("confirm")])
            if option == "2":
                command.extend(["--backup-and-remove-volumes", ask("new")])
        installer.main(["--directory", directory, *command])

    while True:
        print(f"\nAIMER  {project}")
        for number, action in choices.items():
            print(f"{number:>2}  {ACTIONS[action][index]}")
        print(f" 0  {text['quit']}")
        try:
            choice = input("> ").strip()
            if choice == "0":
                return
            if choice not in choices:
                continue
            action = choices[choice]
            if action == "history":
                print("\n".join(log))
                continue
            try:
                execute(action)
            except (ValueError, SystemExit) as exc:
                result = text["failure"]
                if isinstance(exc, ValueError):
                    print(exc)
            else:
                result = text["success"]
            log.append(
                f"{datetime.now(UTC).isoformat(timespec='seconds')}  {ACTIONS[action][index]}  {result}"
            )
            print(result)
        except EOFError:
            return
