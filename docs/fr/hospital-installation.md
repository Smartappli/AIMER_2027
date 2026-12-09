# Installer l’atelier dans un hôpital

[English](../hospital-installation.md) · **Français** · [Nederlands](../nl/hospital-installation.md) · [Deutsch](../de/hospital-installation.md)

L’installateur est destiné à l’équipe informatique. Si vous avez reçu une invitation à utiliser un portail existant, ouvrez l’adresse de votre établissement indiquée dans l’invitation. Sous Windows, ouvrez `install-hospital.cmd`. Sous macOS ou Linux, lancez `./install-hospital.command` depuis le dépôt. L’assistant s’ouvre dans votre navigateur local. Laissez le terminal ouvert et choisissez votre langue dans la liste.

Par défaut, l’assistant peut accéder au dossier personnel de l’opérateur. Pour utiliser des volumes dédiés, définissez `AIMER_INSTALLER_ROOTS` avant le lancement. Indiquez des dossiers existants en chemin absolu, séparés par `;` sous Windows ou `:` sous Linux et macOS. La liste s’applique aussi aux chemins saisis manuellement.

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
