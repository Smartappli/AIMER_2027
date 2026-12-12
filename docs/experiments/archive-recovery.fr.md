# Récupération d’un fonds médical lors d’un changement de moteur post-quantique

## Question expérimentale

Sur un même fonds déjà chiffré, combien d’objets reste-t-il possible de restaurer lorsqu’une ancienne clé devient indisponible ? Quel coût faut-il supporter avant ce retrait pour les conserver ? L’étude porte sur les versions courantes d’objets `AIMERREC` v1 et sur un changement de bibliothèque à algorithmes constants (ML-KEM-768 et ML-DSA-65).

Valbusa et ses collègues décrivent une construction qui permet de mettre à jour l’encapsulation en conservant le contenu chiffré. L’enveloppe AIMER v1 lie l’en-tête au contenu par AES-GCM et couvre les deux par une signature. Notre comparaison utilise les opérations disponibles dans ce format. Albalwy étudie la remise de clés pour des dossiers médicaux et identifie le rescellement complet et la migration d’un fonds parmi les questions non évaluées. Notre expérience compare ces décisions au niveau des dossiers effectivement restitués, avec trois politiques de référence et une quatrième sous contrainte d’écriture. La portée du terme « agilité cryptographique » est précisée dans le document de référence du NIST. [Valbusa et al., SECRYPT 2025](https://www.scitepress.org/PublishedPapers/2025/136410/) · [Albalwy, Electronics 2026, sections 9.3 et 9.4](https://www.mdpi.com/2079-9292/15/21/4984) · [NIST CSWP 39, révision de juin 2026](https://csrc.nist.gov/pubs/cswp/39/upd1/considerations-for-achieving-crypto-agility/final)

## Résultats de l’expérience de référence

Une extension étudie le cas où l’opérateur désigne à l’avance des dossiers qui doivent rester lisibles quelle que soit la clé retirée. Elle reprend le même budget et le même corpus. [Protocole des dossiers désignés](archive-required-records.fr.md)

Sur les 24 archives historiques, **chaque scénario de révocation simple a permis de restituer 21 dossiers** avec 4 843 032 octets réécrits sur un plafond de 8 728 296. Parmi ces dossiers, 18 identifiants sont communs aux deux scénarios. L’identité des trois autres dépend de la génération qui reste lisible. Les cinq processus ont obtenu les mêmes résultats de récupération et les mêmes compteurs. Tous les dossiers étaient lisibles avant révocation dans les quatre bras. [Résultats complets](archive-recovery/summary.json) · [2 520 observations par objet, phase et répétition](archive-recovery/observations.csv)

| Politique | Octets réécrits | Signatures demandées | Dossiers restitués après révocation de v1 | De v2 | Des deux | Temps cumulé de transformation, médiane des cinq passages |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Conservation | 0 | 0 | 12 | 12 | 0 | < 0,01 ms |
| Ciblage de v1 | 8 728 296 | 12 | 24 | 12 | 12 | 117,4 ms |
| Garantie sous budget | 4 843 032 | 18 | 21 | 21 | 18 | 87,5 ms |
| Rescellement intégral | 17 456 592 | 24 | 24 | 24 | 24 | 233,1 ms |

Si l’opérateur connaît la clé qui sera retirée, le ciblage de cette génération conserve les 24 dossiers. Si le retrait peut toucher l’une ou l’autre clé, la garantie sous budget passe de 12 à 21. Garantir 22 dossiers demanderait au moins **9 047 552 octets**, soit 319 256 de plus que le plafond. Ces seuils dépendent de la répartition des tailles et des générations. [Frontière calculée et point vérifié](archive-recovery/summary.json)

![Le plafond de 8 728 296 octets garantit 21 dossiers sur 24 après retrait de v1 ou de v2. Le seuil de 22 commence à 9 047 552 octets.](archive-recovery/frontier.png)

**Le choix change avec la ressource contrainte.** Une rotation a entraîné six appels de lecture de clé publique, deux décapsulations et une signature. L’inventaire vérifié du fonds a lu 17 456 592 octets et effectué 72 appels KMS. Avec un inventaire à reconstruire, le plan sous budget totalise donc 234 appels KMS pour l’inventaire et les rotations, contre 216 pour resceller intégralement sans inventaire préalable. Avec un inventaire déjà disponible, le même plan nécessite 162 appels. Les lectures de contrôle postérieures figurent dans des phases séparées du CSV.

**Le nombre de dossiers et le volume de contenu conduisent aussi à des conclusions différentes.** Après retrait des deux générations, les 18 dossiers restitués par le plan sous budget contiennent 4 751 394 octets de clair. Les 12 dossiers restitués par le ciblage en contiennent 8 667 204. L’objectif étudié donne une voix à chaque dossier. Une priorité clinique, un poids par patient ou une garantie en volume appelleraient une autre fonction de décision.

Le producteur historique utilisait liboqs 0.16.0. Le lecteur de la CI utilisait Python 3.15.3, `cryptography` 51.0.1 et OpenSSL 4.1.1 sous Linux x86-64. Le code du lecteur a été testé sur la révision d’intégration de la PR enregistrée dans la provenance. Les temps sont descriptifs de cet environnement synthétique. Le nombre d’appels n’est pas une estimation de facturation. [Provenance des images](archive-recovery/provenance.json) · [Manifeste des 24 objets](archive-recovery/manifest.json) · [Exécution de référence](https://github.com/Smartappli/AIMER_2027/actions/runs/48932567742) · [Artefact avec les chiffrés exacts et les cinq rapports](https://github.com/Smartappli/AIMER_2027/actions/runs/48932567742/artifacts/16598049681)

## Protocole initial à trois politiques

Ce premier protocole a été publié dans le commit `84a060a`. L’extension décrite plus bas ajoute une quatrième politique et porte à quatre le nombre de lectures par politique.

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

Le champ `single_revocation_frontier` fournit le budget minimal calculé pour chaque nombre de dossiers qu’on veut garantir. L’analyse reconstruit ces seuils à partir des tailles réellement lues lors de l’inventaire et confronte le point choisi aux lectures et écritures observées. Les autres points décrivent des garanties calculées sous les mêmes hypothèses. Le plafond s’applique au quatrième bras. Le rescellement intégral fournit un point de comparaison dont le coût peut dépasser ce plafond.

L’analyse vérifie aussi la génération de clé finale de chaque objet. Pour un dossier demeuré sous sa clé source, les octets réécrits doivent être nuls et le retrait de cette clé doit empêcher sa lecture. Pour un dossier passé à `v3`, la réécriture doit correspondre à sa taille et chaque lecture doit réussir. Cette vérification par dossier détecte un échange de mesures entre deux objets de même taille même si les totaux semblent cohérents. [Test d’échange entre deux dossiers](../../tools/test_archive_priority_comparison.py)

### Rejouer l’expérience complète

Sur un hôte Linux équipé de Git et Docker, partir de la racine du dépôt. Le second argument du script est un nouveau répertoire de résultats situé hors des deux copies du code.

```sh
git worktree add --detach ../aimer-archive-writer 1e3aca3e07d3e455aa513328e3d84ad28bd88024
bash tools/run_archive_study.sh ../aimer-archive-writer ../aimer-archive-results
```

Le workflow construit le producteur historique et le lecteur de la révision testée. Les conteneurs de mesure ont une limite d’un CPU, le réseau désactivé et un système de fichiers racine en lecture seule. La CI dépose le corpus synthétique exact, son manifeste, les cinq rapports, les empreintes des images, le CSV et le résumé JSON dans un artefact conservé 90 jours. Le CSV fournit aussi les tailles de clair, pour distinguer la proportion de dossiers restaurés de la proportion de contenu restauré en octets. [Workflow de reproduction](../../.github/workflows/archive-recovery.yml) · [Script de reproduction](../../tools/run_archive_study.sh)

Le graphique se régénère depuis le résumé avec Matplotlib, déjà verrouillé dans l’environnement d’imagerie.

```sh
uv run --locked --project imaging python tools/plot_archive_recovery.py ../aimer-archive-results/summary.json frontier.png
```
