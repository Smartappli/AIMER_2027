<a id="encrypted-medical-records"></a>

# Dossiers médicaux chiffrés

[English](../medical-records.md) · **Français** · [Nederlands](../nl/medical-records.md) · [Deutsch](../de/medical-records.md)

Le portail crypte chaque image, masque, résultat JSON téléchargé et le point de contrôle du modèle avant son entrée RustFS. Les nouveaux mots de passe utilisent Argon2id. La mise à niveau des hashes de Django déjà supportée sur un identifiant de mot de passe réussi. L'atelier de pratique utilise des données synthétiques. Fournir des clés institutionnelles avant d'ingérer les dossiers de recherche [Comment les dossiers médicaux sont cryptés et signés](architecture.md#how-medical-records-are-encrypted-and-signed).

<a id="trust-and-access"></a>

## Confiance et accès

Chaque écriture génère une clé de document indépendante 256-bit et un nonce 96-bit pour AES-GCM. ML-KEM-768 établit un secret partagé à l'aide d'une clé publique de l'hôpital. HKDF-SHA-384 avec un sel frais et un champ d'information relié à un document dérive la clé d'emballage 256-bit. AES-GCM enveloppe la clé du document. L'enveloppe lie l'institution, le travail, le but de l'objet, l'identificateur et la version clé. Une clé distincte ML-DSA-65 signe un digest de domaine séparé SHA-384 de l'en-tête de l'enveloppe, du chiffrement et de la balise GCM. Le service vérifie l'étiquette GCM et la signature avant de servir tout texte clair. La signature identifie le service institutionnel qui a scellé le dossier. L'approbation d'un clinicien nécessite son propre dossier d'identité et d'autorisation [FIPS NIST 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [Autres produits](https://www.rfc-editor.org/rfc/rfc5869)

Le portail et sa passerelle d'objets interne ASGI utilisent des clés non exportables AWS KMS pour la décapulation et la signature. Utilisation d'opérations publiques liboqs-python avec une construction native épinglée. Chaque clé publique est récupérée au-dessus de l'empreinte authentifiée KMS API, assortie d'une clé immuable ARN, vérifiée pour l'algorithme attendu et vérifiée par rapport à une empreinte digitale inscrite séparément SHA-256. Un registre manquant, un document modifié ou une clé non disponible empêche l'accès. [Spécifications clés de l'AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [limoqs-python](https://github.com/open-quantum-safe/liboqs-python)

1. Dans une région soutenue EU, créer une clé de gestion des clients ML_KEM_768 pour ENCAPSULATE_DECAPSULATE et une clé de ML_DSA_65 pour SIGN_VERIFY pour chaque institution ou équipe qui stocke les documents. Les opérations utilisées par l'application sont GetPublicKey, Decapsulate et Sign. Étendue du rôle de la demande à sa clé approuvée ARNs. Maintenir la suppression et l'administration des politiques clés sous contrôle indépendant. RustFS les identifiants sont configurés séparément.
2. Validation indépendante des ARN et SHA-256 de chaque DER SujetPublicKeyInfo retourné par GetPublicKey avec le gardien de la clé institutionnelle. Installez le registre public à l'extérieur du dépôt. Monter son répertoire en lecture seule en utilisant MEDICAL_KEY_REGISTRY_DIR. Utiliser la base de données numérique réelle ID. Créer des entrées clés distinctes pour les limites d'autorisation distinctes. Cet exemple utilise des identificateurs illustratifs.
3. Définissez un aléatoire distinct MEDICAL_GATEWAY_SECRET d'au moins 32 caractères sur le portail et la passerelle. Restreindre l'entrée de la passerelle aux services autorisés. Utiliser authentifié TLS pour le trafic réseau entre les institutions et se terminer TLS sur les itinéraires de production internes. Protégez les répertoires de travail en texte simple et le spool de téléchargement de Django avec stockage privé soutenu par la mémoire ou chiffré. Le réseau Compose fourni est une installation de recherche locale.
4. Garder un journal d'accès à la base de données restreint aux permissions. Ses lignes RecordAccess tiennent l'acteur, l'institution, le fonctionnement, le statut, l'horodatage et le digest objet opaque. La capacité de passerelle se déplace dans un en-tête d'autorisation. Désactiver header/body l'enregistrement. Transférer les événements à l'espace de stockage des audits institutionnels contrôlé par l'accès, en annexe seulement et surveiller les lacunes. L'administration et la conservation des journaux distincts des rôles des utilisateurs cliniques.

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

1. Activer la version de seau. Restreindre l'accès à toutes les anciennes versions et prendre une sauvegarde cryptée indépendante. Conservez le registre public, la cartographie du locataire à clé et les empreintes digitales signées avec des sauvegardes protégées. Gardez les clés privées sous KMS garde. Vérifier la disponibilité KMS, le recouvrement des comptes et l'accès à chaque clé historique requise dans la région approuvée.
2. Fourniture et authentification d'une nouvelle paire de clés. Publier une nouvelle version de registre atomiquement, la définir active et marquer la version précédente retirée. Les nouveaux écrits utilisent immédiatement la version active. Une version retraitée peut déchiffrer les enregistrements existants.
3. Re-crypter un enregistrement avec `python manage.py seal_medical_record <object-key>`. La commande vérifie les anciennes et nouvelles enveloppes et écrit avec l'original ETag comme condition préalable. Une modification simultanée ou une version manquante du seau arrête l'opération. Pour le texte clair, fournir `--legacy-sha256 <approved-inventory-digest>` après vérification d'une sauvegarde. Les lectures normales rejettent l'héritage du texte clair. Le réencryptage des données existantes nécessite une décision de l'opérateur. La commande prend en charge une seule écriture conditionnelle S3 jusqu'à 5 GiB.
4. Récupération d'essai dans un seau isolé. Restaurer un objet chiffré et son registre approuvé. Vérifier le contenu signé et le comparer avec un répertoire fiable. Tester le refus de la version révoquée et la récupération réussie de la version pivotée. Conservez les entrées de vérification, la date d'essai, la durée de rétablissement, les personnes responsables et les exceptions. Examiner séparément la conservation des versions en texte clair avant la migration.
5. Sur le compromis clé, désactiver la touche affectée KMS et marquer la version du registre révoquée. Examiner l'accès passé et réévaluer la provenance du modèle touché. Une clé de décapsulation privée supprimée peut rendre toutes les copies restantes sous elle irrécupérable. Ne planifiez pas la destruction tant que les gardiens n'auront pas vérifié chaque copie et sauvegarde conservées en vertu de la politique de rétablissement.

<a id="hospital-local-datasets"></a>

## Ensembles de données hospitalières-locales

Utilisez la même enveloppe localement pour un répertoire de DICOM tranches, image/mask paires ou étiquettes de détection. Assigner un actif stable UUID dans l'inventaire de l'établissement. Exécutez `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` sur l'hôpital propre hôte. Pour former ou valider, utilisez `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. Le répertoire de sortie doit être nouveau. Réglez TMPDIR sur un volume privé soutenu par une mémoire ou chiffré avant de lancer l'une ou l'autre commande. Monter les données restaurées en lecture seule sur le chemin existant du travailleur ou de l'évaluateur pour l'étude, puis démonter le volume de traitement en vertu de la politique locale de conservation. Exercer un rôle de récupération dans le cadre de cette institution KMS avant d'enlever les données sources.

La base de données PostgreSQL sur les comptes et le contrôle, les systèmes de fichiers hôtes, les sauvegardes, les journaux, le transport en réseau et les fichiers exportés par les chercheurs nécessitent une protection spécifique au déploiement. Le chiffrement des applications couvre RustFS les dossiers de recherche et les ensembles de données scellés par la commande d'archive locale. Configurer la protection du volume, de la sauvegarde et du transport à chaque installation. [Registre de gouvernance](governance.md)

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).
