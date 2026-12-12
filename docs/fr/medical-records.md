<a id="encrypted-medical-records"></a>

# Dossiers médicaux chiffrés

[English](../medical-records.md) · **Français** · [Nederlands](../nl/medical-records.md) · [Deutsch](../de/medical-records.md)

Enregistrez les clés de l’établissement avant de déposer des données de recherche. Le portail chiffre chaque image, masque, résultat JSON et point de contrôle de modèle avant son stockage dans RustFS. Django utilise Argon2id pour les nouveaux mots de passe et met à niveau les anciennes empreintes compatibles à la prochaine connexion réussie par mot de passe. L’atelier pratique utilise des données synthétiques. [Chiffrement et signature des dossiers médicaux](architecture.md#how-medical-records-are-encrypted-and-signed)

<a id="trust-and-access"></a>

## Confiance et accès

À chaque écriture, le service génère une clé de document indépendante de 256 bits et un nonce de 96 bits pour AES-GCM. ML-KEM-768 établit un secret partagé à partir de la clé publique hospitalière dont l’empreinte a été vérifiée. HKDF-SHA-384 dérive de ce secret une clé de 256 bits, avec un nouveau sel et un champ de contexte propre au document. AES-GCM utilise cette clé pour chiffrer la clé du document. L’enveloppe lie l’établissement, la tâche, la finalité de l’objet, son identifiant et la version de clé. Une clé ML-DSA-65 distincte signe une empreinte SHA-384 portant sur l’en-tête, le texte chiffré et la balise GCM, avec séparation des domaines de signature. Le service vérifie la balise et la signature avant de transmettre les données en clair. La signature identifie le service institutionnel qui a scellé le fichier. L’approbation d’un clinicien nécessite une trace distincte de son identité et de son autorisation. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

Le portail et sa passerelle ASGI interne utilisent des clés AWS KMS non exportables pour la décapsulation et la signature. Le portail utilise la version de `cryptography` verrouillée dans le dépôt pour l’encapsulation et la vérification des signatures avec les clés publiques. Pour chaque clé publique, le service interroge l’API KMS authentifiée, vérifie l’ARN immuable et l’algorithme attendu, puis compare l’empreinte SHA-256 à celle enregistrée séparément. L’absence de registre, l’altération d’un document ou l’indisponibilité d’une clé bloque l’accès. [Spécifications des clés AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [ML-KEM](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mlkem/) · [ML-DSA](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mldsa/)

Avant d’utiliser une clé publique, le portail contrôle son usage et les algorithmes autorisés par KMS. Il vérifie chaque nouvelle signature avec la clé de signature enrôlée avant d’envoyer le dossier chiffré au stockage. [Contrôles des clés](../../website/record_keys.py)

Les tests sur plateformes natives comparent les opérations ML-KEM-768 et ML-DSA-65 à celles d’une compilation indépendante de liboqs. Ils vérifient l’interopérabilité des implémentations testées. La validation FIPS 140-3 concerne un module cryptographique et une configuration précis dans le cadre du CMVP. [NIST CMVP](https://csrc.nist.gov/projects/cryptographic-module-validation-program)

1. Dans une région de l’UE prise en charge, créez deux clés gérées par l’établissement pour chaque hôpital ou équipe qui conserve des dossiers. Utilisez `ML_KEM_768` avec `ENCAPSULATE_DECAPSULATE` et `ML_DSA_65` avec `SIGN_VERIFY`. L’application utilise les opérations `GetPublicKey`, `Decapsulate` et `Sign`. Limitez son rôle aux ARN autorisés. Confiez la suppression des clés et l’administration des politiques à une autorité indépendante. Configurez séparément les identifiants RustFS.
2. Avec la personne responsable des clés dans l’établissement, vérifiez par une voie indépendante l’ARN et l’empreinte SHA-256 de chaque structure `SubjectPublicKeyInfo` au format DER renvoyée par `GetPublicKey`. Installez le registre public hors du dépôt et montez son dossier en lecture seule avec `MEDICAL_KEY_REGISTRY_DIR`. Utilisez l’identifiant numérique réel de l’espace dans la base. Prévoyez des entrées distinctes pour les périmètres d’autorisation distincts. Les identifiants ci-dessous sont fictifs.
3. Définissez sur le portail et la passerelle un secret aléatoire `MEDICAL_GATEWAY_SECRET` dédié, d’au moins 32 caractères. Réservez l’accès à la passerelle aux services autorisés. Utilisez TLS authentifié entre établissements et configurez la terminaison TLS sur les routes internes en production. Protégez les répertoires de travail en clair et le stockage temporaire des dépôts Django par un volume privé en mémoire ou chiffré. Le réseau Compose fourni sert à la recherche locale.
4. Restreignez l’accès au journal en base de données. Chaque ligne `RecordAccess` conserve l’acteur, l’établissement, l’opération, le statut, l’horodatage et une empreinte opaque de l’objet. La passerelle reçoit l’autorisation temporaire dans un en-tête. Désactivez la journalisation des en-têtes et des corps de requêtes. Transmettez les événements dans le journal institutionnel à accès contrôlé et en ajout seul, puis surveillez les interruptions. Séparez la gestion et la conservation du journal des rôles cliniques.

~~~json
{
  "42": {
    "active": "2027-01",
    "versions": {
      "2027-01": {
        "state": "active",
        "region": "eu-central-1",
        "kem": "arn:aws:kms:eu-central-1:111122223333:key/EXAMPLE-KEM-ID",
        "kem_sha256": "<64 lowercase hex characters>",
        "sign": "arn:aws:kms:eu-central-1:111122223333:key/EXAMPLE-SIGN-ID",
        "sign_sha256": "<64 lowercase hex characters>"
      }
    }
  }
}
~~~

<a id="rotation-backups-and-recovery"></a>

## Rotation, sauvegardes et récupération

1. Activez le versionnement du compartiment de stockage. Restreignez l’accès aux anciennes versions et créez une sauvegarde chiffrée indépendante. Sauvegardez avec elle le registre public, la correspondance entre espaces et clés ainsi que les empreintes approuvées. Les clés privées restent sous la garde du KMS. Vérifiez la disponibilité du KMS, la procédure de récupération du compte et l’accès à chaque clé historique nécessaire dans la région approuvée.
2. Créez et authentifiez une nouvelle paire de clés. Publiez la nouvelle version du registre en une opération atomique, activez-la et marquez la précédente comme retirée. Le service utilise immédiatement la version active pour les nouvelles écritures. Une version retirée peut encore déchiffrer les dossiers existants.
3. Pour chiffrer à nouveau un dossier, exécutez `python manage.py seal_medical_record <object-key>`. La commande vérifie les deux enveloppes et conditionne l’écriture à l’ETag d’origine. Elle s’arrête si l’objet a changé ou si le versionnement est désactivé. Pour un ancien objet en clair, vérifiez une sauvegarde puis ajoutez `--legacy-sha256 <approved-inventory-digest>`. La lecture normale refuse ces objets en clair. Le nouveau chiffrement des données existantes relève d’une décision de l’opérateur. La commande accepte une écriture S3 conditionnelle d’au plus 5 Gio.
4. Testez la récupération dans un compartiment isolé. Restaurez un objet chiffré et son registre approuvé. Vérifiez la signature et comparez le contenu à une empreinte d’inventaire de confiance. Testez le refus d’accès avec la version révoquée et la récupération avec la nouvelle version. Conservez les traces d’audit, la date, la durée de restauration, les responsables et les exceptions. Réexaminez séparément la conservation des versions en clair antérieures à la migration.
5. En cas de compromission, désactivez la clé KMS concernée et marquez la version du registre comme révoquée. Examinez les accès antérieurs et la provenance des modèles touchés. Supprimer une clé privée de décapsulation peut rendre irrécupérables les copies encore protégées par celle-ci. Avant de planifier sa destruction, les responsables vérifient chaque copie conservée et chaque sauvegarde selon la politique de récupération.

<a id="hospital-local-datasets"></a>

## Jeux de données conservés à l’hôpital

La même enveloppe peut protéger localement des coupes DICOM, des paires image-masque ou des annotations de détection. Attribuez au jeu de données un UUID stable dans l’inventaire de l’établissement. Sur un hôte de l’hôpital, exécutez `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer`. Pour l’entraînement ou la validation, utilisez `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. Le dossier de sortie doit être nouveau. Avant ces deux commandes, faites pointer `TMPDIR` vers un volume privé en mémoire ou chiffré. Montez les données restaurées en lecture seule au chemin déjà prévu pour le processus de calcul ou l’évaluateur de l’étude. Démontez ensuite le volume selon la politique locale de conservation. Avant toute suppression des données sources, testez la récupération avec le rôle KMS de l’établissement.

Chaque installation doit aussi protéger la base de comptes et de contrôle PostgreSQL, les systèmes de fichiers des hôtes, les sauvegardes, les journaux, les échanges réseau et les exports des chercheurs. Le chiffrement applicatif couvre les dossiers de recherche dans RustFS et les jeux de données scellés par la commande d’archivage locale. Configurez la protection des volumes, des sauvegardes et du transport dans chaque établissement. [Registre de gouvernance](governance.md)

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).
