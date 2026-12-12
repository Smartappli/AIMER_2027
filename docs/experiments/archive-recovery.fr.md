# Récupération d’un fonds médical lors d’un changement de moteur post-quantique

## Question expérimentale

Sur un même fonds déjà chiffré, combien d’objets reste-t-il possible de restaurer lorsqu’une ancienne clé devient indisponible ? Quel coût faut-il supporter avant ce retrait pour les conserver ? L’étude porte sur les versions courantes d’objets `AIMERREC` v1 et sur un changement de bibliothèque à algorithmes constants (ML-KEM-768 et ML-DSA-65).

Valbusa et ses collègues décrivent une construction qui permet de mettre à jour l’encapsulation en conservant le contenu chiffré. L’enveloppe AIMER v1 lie l’en-tête au contenu par AES-GCM et couvre les deux par une signature. Notre comparaison utilise les opérations disponibles dans ce format. Albalwy étudie la remise de clés pour des dossiers médicaux et identifie le rescellement complet et la migration d’un fonds parmi les questions non évaluées. La contribution proposée ici est un protocole apparié qui mesure la récupération et le coût de trois politiques dans une application disponible en source. La portée du terme « agilité cryptographique » est précisée dans le document de référence du NIST. [Valbusa et al., SECRYPT 2025](https://www.scitepress.org/PublishedPapers/2025/136410/) · [Albalwy, Electronics 2026, sections 9.3 et 9.4](https://www.mdpi.com/2079-9292/15/21/4984) · [NIST CSWP 39, révision de juin 2026](https://csrc.nist.gov/pubs/cswp/39/upd1/considerations-for-achieving-crypto-agility/final)

## Protocole fixé avant la mesure

Le producteur historique du commit `1e3aca3` scelle 24 contenus synthétiques distincts. Chaque génération institutionnelle (`v1` et `v2`) comprend quatre objets de chacune des trois tailles de clair, 4 096, 65 536 et 2 097 169 octets. La dernière taille dépasse le bloc de traitement d’un Mio. Le manifeste consigne les identifiants, les générations et les empreintes des contenus et des enveloppes. Les mêmes octets chiffrés servent à toutes les stratégies et aux cinq exécutions dans des processus distincts. La génération est exclue des mesures. [Format et traitement par blocs](../../website/envelope.py)

Au début de la migration, les deux anciennes clés sont retirées des écritures et disponibles en lecture. La clé `v3` est active. Chaque stratégie part d’une copie logique du même objet.

| Politique | Action avant retrait des clés | Hypothèse après révocation de v1 | Hypothèse après révocation de v1 et v2 |
| --- | --- | ---: | ---: |
| Conservation | Conserver les octets et la version de clé | 12/24 | 0/24 |
| Rescellement ciblé | Exécuter la commande de rotation pour les seuls objets de v1 | 24/24 | 12/24 |
| Rescellement intégral | Exécuter la même commande pour chaque objet | 24/24 | 24/24 |

Avant révocation, les trois politiques doivent restituer 24/24 contenus. Le critère principal est la restitution du nombre d’octets attendu avec l’empreinte SHA-256 attendue. Un refus par le registre est enregistré séparément. Une divergence de contenu ou une erreur imprévue invalide l’exécution. Le scénario de retrait des deux clés évalue la conséquence d’un retrait plus large que celui anticipé par le ciblage. Les versions historiques et sauvegardes conservées par un stockage versionné gardent leurs propres dépendances de clés.

Les mesures distinguent l’inventaire vérifié, la transformation et chacune des trois lectures. L’inventaire ouvre chaque objet et vérifie son contenu ainsi que la génération de son en-tête authentifié. Nous publions à la fois le coût des décisions avec inventaire disponible et le coût supplémentaire d’un inventaire à reconstruire pour le ciblage. Les accès au service de clés, les opérations et les octets du stockage sont comptés aux interfaces. La véritable commande de rotation comprend une vérification du nouvel objet avant l’écriture conditionnelle. [Commande de rescellement](../../website/management/commands/seal_medical_record.py) · [Lecture du dossier](../../website/medical_storage.py)

L’ordre des trois politiques varie entre objets. Les temps proviennent d’une horloge monotone. Les cinq répétitions partagent le corpus et servent à observer la variabilité locale. Les objets constituent les unités appariées. Nous publions les observations brutes, les comptes par passage, la médiane des durées cumulées de transformation et les différences appariées. Les résultats décrivent une exécution séquentielle avec clés synthétiques, stockage simulé, appels KMS locaux et journal d’accès simulé. La disponibilité d’un service en charge, les délais réseau, la facturation AWS et le comportement d’un établissement réel demandent des mesures distinctes.

## Préparation des archives

`python -m tools.archive_cohort DOSSIER` crée un nouveau répertoire et publie le manifeste quand tous les fichiers sont prêts. Les clés et les contenus sont dérivés de libellés de test publics. Le scellement utilise l’aléa ordinaire de l’application. Une nouvelle préparation reproduit les clairs et les générations de clés, avec des chiffrés différents. Pour comparer les politiques ou répéter les mesures, réutiliser le même répertoire. Le manifeste identifie le moteur employé et les empreintes des modules Python qui ont produit les objets. [Générateur du corpus](../../tools/archive_cohort.py)

## Extension du protocole avant les cinq mesures de référence

Les trois politiques initiales supposent que l’opérateur sait quelle clé risque de disparaître, ou dispose du budget nécessaire pour tout réécrire. Un quatrième bras traite une autre décision pratique. **Si une génération source quelconque devient illisible, combien d’objets peut-on garantir de restituer pour un budget de réécriture donné ?** Les trois bras initiaux sont conservés et chaque bras est aussi évalué après révocation de `v2` seule. Cette extension a été spécifiée après la mise au point du lecteur d’essai, avant les mesures publiées du quatrième bras.

Le budget de référence est le nombre d’octets chiffrés qu’il faudrait réécrire pour tous les objets `v1`. À ce même plafond, le quatrième bras maximise le nombre d’objets garantis après la perte d’une génération source inconnue. Parmi les choix fournissant cette garantie, il minimise les octets réécrits. L’expérience attribue la même valeur à chaque objet. La clé de destination `v3` reste accessible. Les versions de clé ont ici des libellés de même longueur, ce qui permet d’utiliser la taille initiale comme coût de réécriture et de confronter ce coût aux octets effectivement écrits.

Pour une génération contenant `n` objets, accepter au plus `L` pertes impose de resceller au moins `max(0, n − L)` objets de cette génération. Le choix le moins cher consiste à prendre les plus petits objets de chaque groupe jusqu’à ce quota. La somme de ces coûts donne le budget minimal nécessaire à cette garantie. Chercher le plus petit `L` réalisable détermine ainsi la garantie optimale, indépendamment de la fréquence supposée des incidents. Un test par énumération de petits corpus comparera l’allocation à tous les sous-ensembles possibles. Le scénario de perte simultanée des deux générations mesurera aussi le comportement hors de l’hypothèse de décision.

Le planificateur trie chaque groupe par taille puis par identifiant et recherche le seuil de pertes par dichotomie. Sa sortie est la liste des objets à resceller. L’optimisation discrète en présence d’incertitude est un domaine établi. L’apport évalué ici est l’application de cet objectif de restauration à un inventaire authentifié, avec vérification du budget effectivement écrit. [Planificateur](../../tools/archive_budget.py) · [Comparaison exhaustive](../../tools/test_archive_budget.py) · [Bertsimas et Sim, Mathematical Programming, 2003](https://doi.org/10.1007/s10107-003-0396-4)

## Exécution et unités

Le programme `python -m tools.archive_migration DOSSIER --output passage.json` mesure les quatre politiques sur le même corpus. Le paramètre facultatif `--budget-bytes` change le plafond du quatrième bras. Les lectures utilisent `MedicalStorage.get_object` et les rotations appellent la commande Django `seal_medical_record`. Le substitut du stockage conserve les versions et vérifie la condition `IfMatch` sur l’écriture. Les refus après révocation passent par le registre applicatif. Les mesures d’octets en lecture comptent uniquement les données lues par l’application, y compris le seul préfixe et l’en-tête si l’ouverture s’arrête à la sélection de clé. [Banc de mesure](../../tools/archive_migration.py)

L’analyse `python -m tools.archive_study_summary passage1.json passage2.json passage3.json passage4.json passage5.json --csv observations.csv` produit le résumé JSON sur la sortie standard et les mesures brutes dans le CSV. Un écart de corpus, de budget, d’issue ou de compteurs entre processus interrompt l’agrégation. Les tableaux de récupération utilisent le nombre d’objets distincts. La somme des temps de transformation par passage exclut la préparation du KMS de test, le calcul du plan et les lectures indépendantes de contrôle. Le calcul du plan a sa propre mesure. [Agrégation et export](../../tools/archive_study_summary.py)

Le champ `single_revocation_frontier` fournit le budget minimal calculé pour chaque nombre de dossiers qu’on veut garantir. L’analyse reconstruit ces seuils à partir des tailles réellement lues lors de l’inventaire et confronte le point choisi aux lectures et écritures observées. Les autres points décrivent des garanties calculées sous les mêmes hypothèses. Les quatre politiques sont exécutées au plafond de référence.

### Rejouer l’expérience complète

Sur un hôte Linux équipé de Git et Docker, partir de la racine du dépôt. Le second argument du script est un nouveau répertoire de résultats situé hors des deux copies du code.

```sh
git worktree add --detach ../aimer-archive-writer 1e3aca3e07d3e455aa513328e3d84ad28bd88024
bash tools/run_archive_study.sh ../aimer-archive-writer ../aimer-archive-results
```

Le workflow construit le producteur historique et le lecteur de la révision testée. Les conteneurs de mesure ont une limite d’un CPU, le réseau désactivé et un système de fichiers racine en lecture seule. La CI dépose le corpus synthétique exact, son manifeste, les cinq rapports, les empreintes des images, le CSV et le résumé JSON dans un artefact conservé 90 jours. Le CSV fournit aussi les tailles de clair, pour distinguer la proportion de dossiers restaurés de la proportion de contenu restauré en octets. [Workflow de reproduction](../../.github/workflows/archive-recovery.yml) · [Script de reproduction](../../tools/run_archive_study.sh)
