# Installer l’atelier dans un hôpital

[English](../hospital-installation.md) · **Français** · [Nederlands](../nl/hospital-installation.md) · [Deutsch](../de/hospital-installation.md)

L’installateur est destiné à l’équipe informatique. Si vous avez reçu une invitation à utiliser un portail existant, ouvrez l’adresse de votre établissement indiquée dans l’invitation. Sous Windows, ouvrez `install-hospital.cmd`. Sous macOS ou Linux, lancez `./install-hospital.command` depuis le dépôt. L’assistant s’ouvre dans votre navigateur local. Laissez le terminal ouvert et choisissez votre langue dans la liste.

Par défaut, l’assistant peut accéder au dossier personnel de l’opérateur. Pour utiliser des volumes dédiés, définissez `AIMER_INSTALLER_ROOTS` avant le lancement. Indiquez des dossiers existants en chemin absolu, séparés par `;` sous Windows ou `:` sous Linux et macOS. La liste s’applique aussi aux chemins saisis manuellement.

## Démarrer avec un paquet natif

Vérifiez d’abord l’attestation GitHub du ZIP Windows. Ouvrez [PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature) dans un nouveau dossier vide et indiquez le chemin complet de ce même ZIP à l’invite. Extrayez-le puis contrôlez la signature avant de lancer l’installateur. Vérifiez le statut `Valid`, la présence d’un certificat d’horodatage et le nom complet de l’éditeur communiqué séparément par votre administrateur.

```powershell
$archive = Read-Host 'Chemin complet du ZIP vérifié'
Expand-Archive -LiteralPath $archive -DestinationPath . -ErrorAction Stop
$sig = Get-AuthenticodeSignature -LiteralPath .\aimer\aimer.exe
$sig.Status
$sig.SignerCertificate.Subject
$sig.TimeStamperCertificate.Subject
```

Le nouvel installateur Windows vérifie la signature Authenticode intégrée après le contrôle GitHub. Pour appliquer la mise à jour, il exige aussi le même nom d’éditeur que sur l’exécutable en cours. Les anciens installateurs non signés ne permettent pas cette comparaison. Vérifiez le premier paquet signé séparément avant la migration. Les preuves GitHub hors ligne ne fournissent pas la chaîne de confiance Windows. N’ajoutez jamais l’autorité d’un essai au magasin de confiance Windows.

Si ces contrôles réussissent, ouvrez `aimer.exe` sous Windows. Sous Linux ou macOS, extrayez toute l’archive vérifiée et lancez `./aimer` depuis le dossier `aimer` extrait. Laissez `app` et `_internal` à côté de l’exécutable. [PyInstaller](https://pyinstaller.org/en/stable/runtime-information.html) embarque Python et les bibliothèques de l’assistant. Docker, Compose et un accès réseau restent nécessaires pour construire les images. Dans les commandes ci-dessous, remplacez `uv run --locked python -m tools.install_hospital` par cet exécutable. Sur un dossier déjà préparé, `validate` vérifie la configuration Compose sans démarrer les services.

Pour construire le paquet sur la plateforme cible, lancez `uv run --managed-python --locked --only-group installer python tools/build_hospital_package.py --output packages --compose`. Le workflow **Native hospital installers** produit aussi des paquets de test. L’arbre Git inscrit dans `version.json` identifie les sources. Le fichier SHA-256 joint détecte les erreurs de transfert. Vérifiez séparément la provenance avant déploiement.

## Vérifier une machine avant l’installation

Dans l’assistant, choisissez **Vérifier cette machine** avant de saisir une adresse électronique ou un jeton. Le diagnostic utilise uniquement la destination, le mode et, pour un portail, les deux ports. Il vérifie l’accès au disque, Docker en mode conteneurs Linux et Compose. Si un port est occupé, choisissez **Modifier le port** pour atteindre le champ concerné. Saisissez un port libre et relancez le contrôle. **Installer** répète les contrôles avant toute écriture pour un nouveau site. **Préparer uniquement** reste possible sans Docker. Utilisez `doctor` ci-dessous pour fixer des seuils de capacité ou tester le réseau.

Si le proxy d’inspection TLS interrompt les téléchargements Go ou Python, demandez au service informatique le certificat public de l’autorité au format PEM. Vérifiez son empreinte par un canal indépendant. Gardez le fichier hors du dépôt. Dans le terminal de l’installateur, indiquez son chemin absolu dans `AIMER_BUILD_CA_FILE` avant `up` ou `update apply`.

```powershell
$env:AIMER_BUILD_CA_FILE = "C:\AIMER-IT\proxy-ca.pem"
```

```sh
export AIMER_BUILD_CA_FILE=/etc/aimer/proxy-ca.pem
```

[BuildKit](https://docs.docker.com/build/building/secrets/) monte le certificat uniquement pour les dépendances. Go et [uv](https://docs.astral.sh/uv/concepts/authentication/certificates/) utilisent une copie temporaire des autorités de l’image, enrichie de ce certificat. [Son empreinte invalide le cache](https://docs.docker.com/build/cache/invalidation/) en cas de changement. Ne fournissez aucune clé privée. `--ca-file` configure séparément le nœud en service. Les téléchargements d’images dépendent toujours des autorités reconnues par Docker.

Préparez les sources, uv, Docker et le module Compose en mode conteneurs Linux. Le lanceur accepte aussi Python 3.15 avec cryptography. Depuis la racine du projet, indiquez un dossier qui n’existe pas encore. Sous Windows, remplacez le chemin de l’exemple par un chemin privé sur votre disque.

```sh
uv run --locked --no-dev python -m tools.install_hospital --directory /srv/aimer/north doctor
```

Le diagnostic ne crée aucun fichier dans la destination et ne génère aucun identifiant. Il teste les deux ports locaux. Adaptez-les avec `--port` et `--gateway-port` ou ignorez-les avec `--node`. Fixez vos seuils en Mio avec `--min-disk-mib` et `--min-memory-mib`. Ils valent zéro par défaut. L’espace libre correspond au disque de destination, qui peut différer du stockage Docker. La mémoire est celle du [moteur Docker](https://docs.docker.com/reference/cli/docker/system/info/). La détection d’un pilote ou d’un périphérique ne garantit pas que le calcul pourra l’utiliser.

Ajoutez `--online` pour tester les connexions directes en [TLS 1.2 ou ultérieur](https://www.rfc-editor.org/rfc/rfc8996.html) à registry-1.docker.io, ghcr.io et pypi.org. Le proxy ou le moteur peuvent emprunter un autre chemin. Sans cette option, le diagnostic ignore ces connexions. Pour automatiser le contrôle, utilisez `--json`. Le code de sortie 1 indique un échec. Corrigez le problème signalé avant d’ouvrir l’assistant.

Si vous construisez les images depuis un dossier privé, conservez les droits du site. [Docker reprend les permissions des fichiers](https://docs.docker.com/reference/dockerfile/#copying-from-the-build-context) du contexte de construction local. Avec `umask 077`, `manage.py` peut appartenir à root dans l’image et avoir le mode `0600`. Les images rendent leurs copies des fichiers publics de l’application lisibles par les services sans privilèges. Les fichiers de l’hôte, la clé de l’opérateur et les identifiants du site conservent leurs droits. Si une ancienne image signale `Permission denied` pour `/app/manage.py`, reconstruisez-la avec un paquet contenant ce correctif. Gardez le compte de service sans privilèges.

## Répéter un premier démarrage

Sur une machine Ubuntu jetable équipée de uv, Docker et Compose, lancez la commande suivante depuis la racine du projet. Libérez les ports 8000 et 8002 et prévoyez du temps pour la première construction des images.

```sh
uv run --locked --no-dev python -m tools.smoke_hospital
```

Le workflow **Hospital installation** reprend cet essai sur une [machine hébergée par GitHub](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners). Il crée une clé temporaire et un établissement fictif, vérifie le nœud de calcul et le stockage versionné, puis se connecte comme propriétaire et ouvre l’atelier. Il arrête et redémarre les services avant de répéter les contrôles avec les identifiants initiaux. Le script supprime son projet et ses volumes. Les images construites peuvent rester sur la machine. Cet essai couvre la configuration locale sur processeur. Le certificat TLS et les clés médicales de l’établissement nécessitent une recette distincte.

```mermaid
flowchart TD
    Q{"Cet hôpital dispose-t-il déjà d’un portail AIMER ?"}
    Q -->|Non| P["Portail autonome : comptes, stockage et calcul"]
    Q -->|Oui| N["Nœud de calcul : rejoindre le portail existant"]
    P --> R["Vérifier la destination et les accès"]
    N --> R
    R --> F["Préparer uniquement : écrire la configuration privée"]
    R --> D["Installer : construire et démarrer les services"]
```

## Comprendre les conséquences de chaque choix

| Choix | Quand le choisir | Effet sur cette machine |
| --- | --- | --- |
| Portail autonome | L’établissement crée son propre portail. | Héberge les comptes, la base, le catalogue, le stockage et un worker. L’établissement gère les sauvegardes, les accès, TLS et les clés. |
| Nœud de calcul | Le portail existe et une autre machine doit traiter ses travaux. | Lit le dossier de données choisi, contacte le portail en HTTPS et lui renvoie les résultats. Un jeton propre à l’hôpital est nécessaire. |
| Préparer uniquement | Le DNS, les certificats ou Docker sont encore en préparation. | Écrit la configuration et les secrets hors du dépôt. Vous pouvez les vérifier avant de démarrer. |
| Installer | Docker Compose et un moteur de conteneurs Linux sont prêts. | Télécharge ou construit aussi les images et démarre les services. Le premier démarrage nécessite de l’espace disque et un accès réseau. |

## Portail autonome, pas à pas

1. Saisissez le nom de l’établissement, un sous-domaine court tel que `north-hospital`, le domaine d’administration et deux adresses électroniques distinctes. L’administrateur gère les établissements. Le propriétaire gère l’équipe, les études et les traitements de cet espace.
2. Choisissez un nouveau dossier privé, hors du dépôt et hors des données déjà montées. Limitez ses permissions aux opérateurs, y compris les listes de contrôle d’accès Windows. Il contient les identifiants chiffrés dans `credentials.enc`. Le dossier de données du worker est monté en lecture seule.
3. Pour une répétition, utilisez `localhost` et deux ports disponibles distincts. Pour un établissement, préparez la configuration, faites pointer les noms DNS d’administration et d’hôpital vers le proxy, puis adaptez `ingress.nginx.conf.example` au certificat TLS. Le portail et la passerelle écoutent sur la boucle locale. Sélectionnez le certificat de l’autorité privée si nécessaire pour le worker.
4. Relisez le récapitulatif et choisissez l’action. L’installation migre PostgreSQL 19, crée l’établissement, active le versionnement RustFS, démarre le catalogue et vérifie le worker. Pour la répétition sur le port 8000, ouvrez `http://north-hospital.localhost:8000/workshop/` comme propriétaire et `http://localhost:8000/admin/` comme administrateur. Avant de stocker des dossiers médicaux, inscrivez les clés institutionnelles dans `keys/registry.json` sous l’identifiant numérique du tenant, accordez au service son identité KMS et choisissez **Vérifier le stockage médical** sur un exemple synthétique.

Chargez le modèle Nginx dans le contexte `http`. Le portail et la passerelle écrivent dans `/var/log/nginx/aimer-access.log` l’heure, le site configuré, un identifiant généré par Nginx, la méthode, le statut, le nombre d’octets du corps envoyé et la durée. Ce format exclut les adresses IP, les URL, les référents, les cookies et les en-têtes d’autorisation. Sur une installation existante, vérifiez les directives `access_log` effectives, les permissions et la rotation du fichier. Validez la configuration avec `nginx -t` avant de la recharger. Les journaux d’erreur, les collecteurs et les archives ont leur propre configuration. [Nginx](https://nginx.org/en/docs/http/ngx_http_log_module.html) · [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)

## Retrouver les identifiants initiaux et sauvegarder la clé

L’installateur chiffre les mots de passe du portail et le jeton du worker avec AES-256-GCM. Par défaut, la clé de l’opérateur se trouve dans `~/.aimer/installer.key`. Pour utiliser une clé fournie par l’établissement, définissez `AIMER_INSTALLER_KEY_FILE` avant le démarrage. Sa valeur est le chemin d’un fichier externe contenant les 32 octets bruts de la clé. Le lanceur graphique et le terminal doivent utiliser la même clé. Sauvegardez-la séparément du dossier d’installation avec un accès restreint. La restauration nécessite les deux.

Docker reçoit les identifiants nécessaires à chaque service. Un administrateur du moteur Docker peut lire les secrets en cours d’utilisation. Restreignez également l’accès aux exports des conteneurs et aux sauvegardes de l’hôte.

Pour configurer un mot de passe facultatif, lancez `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential-set SMTP_PASSWORD`. Saisissez sa valeur à l’invite masquée. Les réglages ordinaires comme `FLOWER_ADDRESS` restent dans `settings.env`.

Depuis le dépôt, exécutez cette commande dans un terminal interactif privé. Remplacez le chemin par celui de l’installation. Utilisez `owner-password` pour le propriétaire de l’espace ou `worker-token` pour un nœud de calcul.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential admin-password
```

Pour une installation créée avec une ancienne version, sauvegardez le dossier privé, puis exécutez `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north migrate-credentials` avant de reprendre. La migration conserve les identifiants existants. En cas de perte de la clé, restaurez sa copie de sauvegarde.

## Raccorder un nœud de calcul

Saisissez l’origine HTTPS exacte du portail. Vérifiez le nom d’hôte auprès de l’administrateur avant de saisir le jeton du worker. Choisissez un identifiant de nœud unique et un dossier local réservé aux études autorisées, monté sous `/site`. Placez les données d’entraînement dans `datasets/` et les manifestes fédérés dans `federation/`. Démarrez le nœud et vérifiez sa présence, ses appareils et la file de travaux sur le tableau de bord du propriétaire. Par défaut, le worker utilise le CPU. Un GPU ou NPU requiert un pilote, un environnement d’exécution, un accès au périphérique et un moteur d’entraînement compatibles.

## Reprendre, vérifier, arrêter et sauvegarder

Après un redémarrage ou un échec, choisissez **Reprendre une installation** et le dossier contenant `hospital.json`. Consultez l’étape en échec dans la fenêtre de lancement, corrigez la cause et reprenez dans ce dossier pour conserver les identifiants et les volumes. Voici un exemple de commandes Unix. Pour ouvrir l’interface, utilisez aussi `uv run --locked python -m tools.install_hospital gui`.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check --medical
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
```

L’arrêt conserve les volumes. Sauvegardez PostgreSQL, les objets versionnés, la configuration privée et le registre de clés. Testez la restauration avec les dépositaires des clés de l’hôpital. Placez les réglages Compose supplémentaires dans le fichier privé `compose.local.yaml`. L’assistant installe le portail ou le nœud. Une étude chiffrée interhospitalière demande une inscription et des évaluateurs distincts. [Garde des clés](medical-records.md) · [Configuration fédérée](secure-aggregation.md) · [Exploitation](exploitation.md)

## Sauvegarder à l’arrêt et répéter une restauration

Choisissez un emplacement privé et durable, hors des dossiers temporaires. L’installateur dépose un petit fichier `.aimer-mount` dans chacun des répertoires locaux `keys`, `trust` et `data` qu’il gère. Conservez ces fichiers même avant le premier enregistrement de clés. Les jeux de données externes restent intacts.

Si un répertoire géré disparaît, utilisez `status` et `stop`. Le site incomplet ne peut ni démarrer ni produire une nouvelle sauvegarde. Vous pouvez récupérer le répertoire d’origine depuis une copie vérifiée, y compris `keys/registry.json` si des clés ont été enregistrées. Vous pouvez aussi utiliser `restore` comme indiqué ci-dessous pour restaurer une sauvegarde complète dans un nouveau dossier. Cette opération ne lit pas le site endommagé. Laissez-le arrêté. Un dossier vide ne remplace pas le registre des clés. Lancez `validate` puis, après le redémarrage, `check --medical` avant toute reprise clinique.

Attendez la fin des traitements et des tours fédérés. Arrêtez tous les services, y compris les services facultatifs, et laissez-les arrêtés pendant la copie. Une [sauvegarde physique de PostgreSQL](https://www.postgresql.org/docs/current/backup-file.html) exige un ensemble de fichiers cohérent. Choisissez un nouveau dossier privé hors du dépôt, de l’installation et des données externes. Docker utilise [Restic 0.20.0](https://hub.docker.com/r/restic/restic/tags?name=0.20.0) avec une empreinte d’image fixe. Si nécessaire, téléchargez cette image avant la maintenance.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north backup /secure/north-01
```

La copie chiffrée comprend le dossier privé, le registre des clés et les volumes persistants locaux de Compose. Prévoyez séparément les données externes, la clé de l’opérateur, les services de clés externes et les images. Un nœud seul ne contient aucun volume du portail. La commande refuse les configurations Compose personnalisées. Le mot de passe dérive de la clé de l’opérateur. Conservez cette clé séparément. Attendez l’apparition du fichier `complete` avant de copier la sauvegarde entière hors de la machine. L’installateur exécute [`restic check --read-data`](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency) avant de créer ce témoin puis avant la restauration. Prévoyez le temps d’une relecture intégrale.

Utilisez la même révision du logiciel, des images compatibles et la clé d’origine. Choisissez un nouveau dossier. Vérifiez les chemins externes et gardez le site d’origine arrêté avant de lancer `up`. Les deux projets partagent l’identité de l’établissement, le nœud de calcul et les ports.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered restore /secure/north-01
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered check
```

Restic vérifie les fichiers restaurés. La restauration crée des volumes indépendants et préserve le site d’origine. Connectez-vous, ouvrez un dossier témoin et lancez `check --medical` avec l’établissement avant de reprendre le traitement de données médicales. En cas d’échec, gardez les deux sites arrêtés pendant le diagnostic. La recette Ubuntu vérifie une ligne en base et deux versions d’un objet fictif après restauration.

## Rechercher et préparer une mise à jour

**Pour les responsables de publication.** Protégez l’environnement GitHub `windows-signing` par une règle de déploiement limitée à `main` et une approbation. Liez l’identité fédérée Azure au dépôt et à cet environnement via [OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure). Limitez le droit de signature au [profil Microsoft Artifact Signing](https://github.com/Azure/artifact-signing-action) choisi. Dans GitHub, définissez les variables d’environnement `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AIMER_SIGNING_ENDPOINT`, `AIMER_SIGNING_ACCOUNT` et `AIMER_SIGNING_PROFILE`. Définissez `AIMER_SIGNING_SUBJECT` au niveau du dépôt avec le sujet exact du certificat renvoyé par PowerShell. Aucune clé de signature ne rejoint le dépôt. Sans cette configuration, la publication manuelle conjointe Windows et Linux échoue. Les PR produisent des paquets de test non signés. Une tâche distincte vérifie l’exécutable horodaté et reconstruit le ZIP et son empreinte avant l’attestation.

Ces commandes facultatives utilisent [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify) avec un accès en lecture. Seule une exécution de **Native hospital installers** lancée manuellement sur `main` peut attester les archives. Lancez la construction macOS séparément. Les essais de PR sont exclus. Examinez la révision proposée et placez son empreinte complète approuvée dans `COMMIT`. Exécutez les deux premières commandes sur un poste connecté. La dernière sert à vérifier hors ligne une archive transférée dont le chemin figure dans `ARCHIVE`. Préparez séparément [l’attestation et la racine de confiance](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/verifying-attestations-offline).

```sh
./aimer --directory /srv/aimer/north update check
./aimer --directory /srv/aimer/north update fetch "$COMMIT" /secure/delivery-01
./aimer --directory /srv/aimer/north update verify "$COMMIT" "$ARCHIVE" --bundle proof.jsonl --trusted-root trusted_root.jsonl
```

L’exécutable vérifie que la révision proposée descend de la sienne. Depuis les sources, effectuez vous-même ce contrôle. Le téléchargement doit correspondre au dépôt, au workflow, à la branche et au commit approuvé. Les archives expirent après sept jours. La commande dépose le paquet vérifié dans un nouveau dossier et laisse les services en l’état. Conservez le paquet précédent et testez la restauration avant d’appliquer la mise à jour.

## Planifier la recherche de mises à jour

Sur un site connecté, utilisez le paquet natif installé. Lancez la première commande sous le compte qui exécutera la tâche, avec un accès en lecture via GitHub CLI. Elle affiche un rapport JSON. La seconde télécharge aussi la nouvelle version dans un cache privé, hors du logiciel, du site et des jeux de données. Les services restent actifs et l’archive téléchargée n’est jamais exécutée par cette tâche.

```sh
/opt/aimer/aimer --directory /srv/aimer/north update sync
/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

Le rapport indique `current` si la version est à jour ou `available` si une nouvelle version existe. Avec un cache, `staged` confirme la [vérification](https://cli.github.com/manual/gh_attestation_verify) d’une nouvelle archive et `cached` celle d’une archive déjà présente. Sous Windows, l’éditeur doit aussi correspondre. Le chemin `archive` est relatif au cache. Examinez `approved_commit` avant de lancer `update apply`. En cas de code 1, consultez le journal de la tâche et vérifiez l’espace disponible. La commande conserve les anciennes versions et refuse les sites hors ligne.

Adaptez les chemins et choisissez un seul planificateur. Cet [exemple Windows](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/register-scheduledtask) enregistre une tâche quotidienne à 6 h pour l’utilisateur actuel. Vérifiez les conditions d’ouverture de session et l’historique. Supprimez la tâche dans le Planificateur lors du retrait du site.

Réservez l’accès à `C:\Private` à l’opérateur. Enregistrez le premier bloc dans `C:\Private\aimer-sync.ps1` et suivez la politique de signature des scripts de votre établissement. Ce script [consigne le rapport et les erreurs](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_redirection?view=powershell-5.1) dans `aimer-sync.log` et renvoie le code de sortie de l’installateur. Chaque exécution de la commande remplace le rapport précédent. Consultez ce fichier privé pour lire le JSON ou les détails d’une erreur. Après la bascule, adaptez les chemins du script et signez-le de nouveau si nécessaire.

```powershell
$ErrorActionPreference = 'Continue'
& 'C:\AIMER\aimer.exe' --directory 'C:\Sites\north' update sync --cache 'C:\Private\aimer-updates' 2>&1 | Out-File -LiteralPath 'C:\Private\aimer-sync.log' -Encoding utf8 -ErrorAction Stop
if ($null -eq $LASTEXITCODE) { exit 1 }
exit $LASTEXITCODE
```

Testez le script, puis enregistrez la tâche dans PowerShell.

```powershell
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument '-NoProfile -NonInteractive -File "C:\Private\aimer-sync.ps1"'
$trigger = New-ScheduledTaskTrigger -Daily -At 6am
Register-ScheduledTask -TaskName 'AIMER-North-Updates' -Action $action -Trigger $trigger
```

Sous Linux, enregistrez les deux fichiers ci-dessous pour un [minuteur utilisateur systemd](https://man7.org/linux/man-pages/man5/systemd.timer.5.html). Lancez `systemctl --user daemon-reload` puis `systemctl --user enable --now aimer-sync.timer`. Consultez `journalctl --user -u aimer-sync.service`. Le gestionnaire de l’utilisateur doit fonctionner. Pour arrêter la planification, utilisez `systemctl --user disable --now aimer-sync.timer`. Après une bascule réussie, adaptez la tâche au nouvel exécutable et au nouveau dossier du site. Après modification du service, relancez `systemctl --user daemon-reload` et vérifiez la prochaine exécution.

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

## Basculer pendant la maintenance

Utilisez l’exécutable actuel sur une machine connectée. Attendez la fin des traitements et des tours fédérés, bloquez les accès des utilisateurs et des nœuds distants, puis lancez `stop`. L’option `--maintenance` confirme ces opérations. Elle ne coupe pas le réseau. Gardez le site isolé jusqu’à la validation. Prévoyez un nouveau dossier privé et assez d’espace pour l’archive, la sauvegarde et un second jeu de volumes. Pour un portail dont les clés sont inscrites, ajoutez `--medical`.

```sh
./aimer --directory /srv/aimer/north update apply "$COMMIT" "$ARCHIVE" /secure/upgrade-01 --maintenance
```

L’assistant revérifie la révision approuvée et sa signature, sauvegarde le site arrêté, restaure un projet distinct, puis lance `validate`, `up` et `check` avec le nouvel exécutable. Si le démarrage ou les contrôles échouent, il redémarre le site initial uniquement après avoir confirmé l’arrêt de la nouvelle instance. Une erreur de préparation laisse le site initial arrêté. Après une interruption, inspectez les deux projets avant tout redémarrage.

En cas de succès, utilisez `/secure/upgrade-01/aimer/aimer` avec `--directory /secure/upgrade-01/site`. Laissez le site initial arrêté. Vérifiez la connexion et un dossier témoin avant de rétablir les accès. Dès que les écritures reprennent, revenir aux anciens volumes ferait perdre les modifications ultérieures.

## Examiner une bascule interrompue

Gardez les accès bloqués. Indiquez le dossier du site initial et la destination passée à `update apply`. Dès la sauvegarde, l’installateur enregistre chaque étape dans `handover.json`, dans le dossier privé de mise à jour. Le diagnostic compare la dernière étape enregistrée avec l’activité Docker des deux projets. Il ne contacte pas GitHub et ne démarre aucun service. Sous Linux, l’installateur [synchronise le dossier parent](https://man7.org/linux/man-pages/man2/fsync.2.html) après remplacement du fichier. Si le système de fichiers ne le permet pas, vérifiez les deux projets manuellement après une panne de la machine.

```sh
./aimer --directory /srv/aimer/north update status /secure/upgrade-01
```

`candidate_checked` indique que le nouveau site a réussi ses contrôles. `original_checked` signifie que la mise à jour a échoué et que le site initial a réussi ses contrôles après redémarrage. Le code 0 indique que l’activité observée correspond à l’une de ces situations. Un seul conteneur en cours d’exécution suffit pour afficher `active`. Vérifiez la connexion et un dossier témoin avant de rétablir les accès.

Le code 2 signale une bascule inachevée, un état inconnu ou une incohérence avec le journal. Le code 1 indique un journal ou un site illisible ou invalide. Maintenez l’isolement, examinez les conteneurs et l’utilisation des volumes, puis identifiez la copie qui a reçu les dernières écritures. Ne redémarrez jamais une seconde copie sur la seule foi du journal. L’essai Ubuntu reproduit cette séquence avec la même révision du logiciel. La vérification des signatures des versions est distincte.

## Démarrer sans télécharger les images Docker sur site

Utilisez le même paquet vérifié, le même mode et la même architecture Linux sur les deux machines. Sur un poste d’essai connecté, démarrez un établissement fictif avec les réglages standard et exécutez la première commande. Transférez le dossier obtenu et l’assistant sur le poste isolé. Transmettez l’empreinte SHA-256 affichée par un canal de confiance distinct. Sur la destination, choisissez **Préparer uniquement** pour un nouveau site, placez cette valeur dans `SHA256` et exécutez les deux dernières commandes.

```sh
./aimer --directory /srv/aimer/demo offline export /secure/transfer
./aimer --directory /srv/aimer/north offline import /media/transfer --sha256 "$SHA256"
./aimer --directory /srv/aimer/north up
```

Le kit contient les [images Docker](https://docs.docker.com/reference/cli/docker/image/save/) et un manifeste. Les identifiants et les volumes restent sur le poste initial. Avant de [charger les images](https://docs.docker.com/reference/cli/docker/image/load/), l’assistant vérifie le manifeste, l’archive, la révision, l’architecture et les services. Compose utilise alors les images locales sans construction ni téléchargement. Prévoyez séparément Docker, Compose, Restic pour les sauvegardes et les modèles facultatifs. Gardez le paquet et les images correspondantes pour la restauration. Après un changement de machine ou un nettoyage des images, relancez `offline import` sur le site arrêté avec le même kit et l’empreinte obtenue séparément. La commande recrée les références manquantes et préserve la configuration enregistrée. Les mises à jour en ligne sont désactivées dans ce mode. Le portail local peut fonctionner isolé. Un nœud distant doit toujours joindre son portail.

## Entretenir ou désinstaller un site

Ouvrez un terminal dans le paquet extrait. Le menu regroupe l’état des services, la validation de la configuration, le redémarrage, la sauvegarde, la restauration et la recherche de mises à jour. Le journal de session conserve en mémoire les 20 dernières actions, leur heure UTC et leur résultat. Docker et l’assistant peuvent afficher des diagnostics supplémentaires dans le terminal.

```sh
./aimer --directory /srv/aimer/north maintenance --language fr
```

Pour désinstaller, terminez les traitements et arrêtez les services. Choisissez **Désinstaller les services arrêtés** et confirmez l’identifiant exact du projet affiché. Par défaut, [Compose retire les conteneurs et réseaux](https://docs.docker.com/reference/cli/docker/compose/down/) et conserve les volumes. Relancez `up` avec le dossier initial pour repartir. Le second choix supprime les volumes du projet après une nouvelle sauvegarde vérifiée. Un échec de sauvegarde annule la suppression. Les fichiers privés, données externes, clés et images restent en place dans les deux cas. Après suppression des volumes, restaurez dans un nouveau dossier avant de redémarrer.

<a id="local-inference"></a>

## Génération locale et recherche sémantique privée

L’établissement peut activer séparément la génération et la recherche sémantique sur son serveur Ollama. Dans le service `knowledge`, renseignez `OLLAMA_URL` pour utiliser le modèle de génération par défaut `medgemma2:26b`. Dans le portail, renseignez `WORKSPACE_EMBEDDING_URL` pour calculer les vecteurs des passages privés avec BGE-M3. Lorsque les services partagent le réseau Compose d’Ollama, les deux adresses peuvent prendre la valeur `http://ollama:11434`. Prévoyez la mémoire et l’espace disque pour les modèles retenus.

Pour un atelier géré depuis la racine du dépôt, utilisez le même projet Compose et le même fichier d’environnement à chaque étape. Démarrez Ollama, installez les modèles utiles dans son volume persistant, puis recréez les services concernés pour appliquer leurs réglages. Exécutez uniquement les téléchargements correspondant aux fonctions activées.

```sh
docker compose --profile local-generation up -d ollama
docker compose exec ollama ollama pull medgemma2:26b
docker compose exec ollama ollama pull bge-m3:567m
docker compose up -d --force-recreate knowledge portal
```

Pour un hôpital autonome qui héberge son propre Ollama, renseignez `http://ollama:11434` pour les URL souhaitées dans son `settings.env`. Depuis le dépôt, indiquez le dossier d’installation de l’hôpital. L’installateur lance le service Ollama de son profil et télécharge les modèles dans le volume de cet hôpital. Passez un seul nom de modèle pour activer une seule fonction.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference install medgemma2:26b bge-m3:567m
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
```

Pour un hôpital autonome, conservez les réglages dans le dossier d’installation de l’établissement et appliquez les changements du portail et de Knowledge avec l’action **up** de l’installateur. Si un autre projet institutionnel héberge Ollama, rattachez uniquement les services consommateurs à son réseau privé d’inférence dans le `compose.local.yaml` de l’hôpital. Gardez la base du catalogue, Qdrant et Neo4j sur le réseau de l’hôpital. Installez les modèles dans le projet propriétaire d’Ollama. Pour le projet `aimer` avec la surcharge Knowledge de l’hôte, le réseau d’inférence se nomme `aimer_inference`.

### Vérifier le démarrage et reproduire une recherche à froid

Dès que son API HTTP répond, le catalogue peut fournir les références pendant le chargement du modèle. Pour un hôpital autonome, les commandes de l’installateur ci-dessous consultent d’abord l’état de la génération via le point d’accès `/generation/status` du service Knowledge, puis indexent les sources privées existantes après les migrations et l’activation de la recherche sémantique. Le premier contrôle peut indiquer `disabled` même si les embeddings sont activés sur le portail.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference sync-embeddings
```

Pour un essai à froid sur une instance de test ou en maintenance, connectez-vous, ouvrez le **Catalogue scientifique**, redémarrez le service Ollama de l’établissement et vérifiez que `ollama ps` affiche initialement une liste vide. Soumettez *ulcères en coloscopie*, avec segmentation, images 2D et masques, en laissant les mots-clés de découverte publique vides. Mesurez séparément le délai de la bibliographie et celui de la synthèse finale. Une étude portant uniquement sur des polypes ne suffit pas à étayer un choix de modèle pour des ulcères.

Si `warming` persiste, consultez les journaux de Knowledge et d’Ollama dans leurs projets Compose respectifs. Vérifiez les modèles installés sur le serveur Ollama et sa connexion aux services qui l’utilisent. Sur CPU avec une mémoire limitée, `OLLAMA_CPU_REPACK=0` peut réduire le coût du démarrage. Recréez le service Ollama pour appliquer le réglage. Avec `OLLAMA_PRELOAD=0`, le chargement se fait à la demande. Chaque requête HTTP du portail dispose de 45 secondes. Avec le modèle en mémoire, le classement en arrière-plan peut se poursuivre jusqu’à 90 secondes pendant que le portail consulte brièvement son état. Les clients synchrones disposent de 40 secondes pour le classement. La durée depuis le clic comprend aussi le chargement du modèle. [Routage et champs de la réponse](knowledge.md)
