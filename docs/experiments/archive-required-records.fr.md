# Garantir la récupération de dossiers désignés avant la rotation des clés

Sur les 24 archives de l’étude de référence, le plan sous budget a permis de relire 21 dossiers après le retrait de chacune des deux clés sources. Seuls 18 identifiants figuraient dans les deux ensembles. Que coûte l’exigence de retrouver des dossiers précis dans les deux cas ? [Étude de référence](archive-recovery.fr.md)

Le NIST recommande de définir les priorités de reprise des ressources d’un système à partir des activités qu’elles soutiennent et de l’impact d’une interruption. Ici, l’opérateur désigne explicitement les dossiers à protéger. L’expérience mesure le coût de ce choix sur des données synthétiques. La sélection ci-dessous sert uniquement à reproduire l’essai. [NIST SP 800-34 Rev. 1, § 3.2.3](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf#page=33)

## Résultats sur le fonds de référence

Avec un plafond de **8 728 296 octets**, les quatre dossiers désignés sont lisibles après chacun des retraits. Leur protection réduit de deux le nombre total de dossiers garantis. Le tableau compare les mêmes 24 fichiers chiffrés et les mêmes quatre identifiants dans les deux configurations. [Comparaison par identifiant](archive-recovery/required-records/comparison.json)

| Plan | Octets réécrits | Dossiers lus après retrait de v1 | Après retrait de v2 | Identifiants communs aux deux retraits | Parmi les quatre désignés, lisibles dans les deux cas |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sans dossier imposé | 4 843 032 | 21 | 21 | 18 | 2 |
| Avec les quatre dossiers imposés | 8 623 790 | 19 | 19 | 14 | **4** |

Le seul rescellement des quatre dossiers désignés nécessite 8 409 040 octets. Les protéger tout en maximisant la récupération globale a demandé 3 780 758 octets de plus que le plan sans obligation. Les deux configurations ont chacune été exécutées dans cinq processus sous Windows avec le lecteur `9dd91ce`. Chaque processus a relu le corpus produit par liboqs et archivé lors de l’étude de référence. Les identifiants restitués et les compteurs concordent entre les cinq passages. [Mesures par objet et par passage](archive-recovery/required-records/observations.csv) · [Résumé et provenance](archive-recovery/required-records/summary.json) · [Corpus historique](archive-recovery/manifest.json)

**Quel budget permet de retrouver un vingtième dossier tout en protégeant les quatre désignés ?** Deux exécutions complémentaires sur ces mêmes fichiers ont vérifié le seuil calculé. Avec 8 765 043 octets disponibles, 19 dossiers ont été restitués dans chacun des deux scénarios. Avec **8 765 044 octets**, 20 l’ont été. Les quatre désignés sont restés lisibles dans les deux scénarios à chaque essai. Il manquait donc **36 748 octets** au plafond initial pour cette garantie. Ce seuil dépend des tailles du corpus et de la sélection. [Lectures et écritures des deux essais au seuil](archive-recovery/required-records/boundary-observations.csv)

Une reproduction sous Linux a généré 24 nouveaux chiffrés à partir des mêmes contenus synthétiques et obtenu les mêmes résultats par dossier désigné et les mêmes volumes de réécriture. Les deux CSV de la CI, soit 5 040 observations, et la comparaison de chacune des cinq paires ont été recalculés à partir des rapports bruts téléchargés. [Exécution de la CI](https://github.com/Smartappli/AIMER_2027/actions/runs/48937389163) · [Corpus et rapports correspondants](https://github.com/Smartappli/AIMER_2027/actions/runs/48937389163/artifacts/16601081513)

## Sélection fixée avant les mesures

Dans chaque génération source, on retient les deux premiers identifiants par ordre lexicographique parmi les quatre dossiers de 2 097 169 octets de clair. Choisir la plus grande taille rend visible la concurrence entre ces réécritures et la sauvegarde de plusieurs petits dossiers. Le tri départage les dossiers de même taille de façon reproductible. [Manifeste des 24 objets](archive-recovery/manifest.json)

| Génération source | Identifiant complet du dossier à protéger |
| --- | --- |
| v1 | `hospitals/71/9ea82e91-6e6e-5aec-8b0a-478d52f4ca4c/synthetic.bin` |
| v1 | `hospitals/71/c6f52f1a-019f-5bbc-adcc-e766e295210d/synthetic.bin` |
| v2 | `hospitals/71/267df9ee-b28d-5269-9dda-4161066ca552/synthetic.bin` |
| v2 | `hospitals/71/414a3e81-2bcd-5302-ba31-8798ca0283b5/synthetic.bin` |

## Allocation et vérification

Le plafond est fixé à 8 728 296 octets réécrits, comme dans l’étude de référence. La clé de destination `v3` reste disponible. Le planificateur réserve le coût de rescellement des dossiers désignés par `required_ids`. Si leur coût dépasse le plafond, la demande est irréalisable. Avec le solde, il maximise le nombre de dossiers lisibles dans le pire des deux retraits possibles. À garantie égale, il minimise les octets réécrits.

Après réservation, si une génération compte encore `n` dossiers sans protection et qu’on tolère au plus `L` pertes, il suffit d’en resceller les `max(0, n − L)` moins coûteux. L’énumération de tous les sous-ensembles sur de petits inventaires permet de vérifier indépendamment le calcul. [Planificateur](../../tools/archive_budget.py) · [Tests par énumération](../../tools/test_archive_budget.py)

Le critère principal est la restitution exacte des **quatre dossiers désignés** après le retrait de `v1` seule puis, dans un scénario distinct, de `v2` seule. Pour chaque objet relu par l’application, le banc d’essai vérifie la taille du contenu et son empreinte SHA-256. À corpus et plafond identiques, on compare les plans avec et sans dossiers imposés sur les octets effectivement écrits, le nombre de dossiers restitués dans chaque scénario et le nombre d’identifiants communs. Le modèle donne le même poids à chaque dossier dans le décompte et porte sur la version courante des objets.

## Désigner des dossiers dans le banc d’essai

Depuis la racine du dépôt, sur un corpus préparé, répéter `--require-record` pour chaque identifiant complet. Sous Bash, cette commande utilise la sélection de référence. [Liste des quatre identifiants](../../tools/fixtures/archive_required_records.txt)

```bash
options=()
while IFS= read -r dossier; do
    options+=(--require-record "$dossier")
done < tools/fixtures/archive_required_records.txt
python -m tools.archive_migration corpus --budget-bytes 8728296 \
    "${options[@]}" --output passage-designe.json
```

Le rapport enregistre les identifiants retenus dans `required_ids`. Si leur coût dépasse le plafond, le calcul indique le nombre d’octets manquants et s’arrête avant la première rotation. Omettre l’option reproduit le calcul initial. L’analyse peut aussi relire les anciens rapports dépourvus de ce champ. Elle refuse de regrouper des répétitions qui imposent des dossiers différents.

Dans le résumé, `required_rewrite_bytes` est le coût des seuls dossiers imposés. Le premier point de `single_revocation_frontier` commence à ce coût. Les lectures du bras sous budget sont contrôlées par identifiant après chaque retrait, de sorte qu’un autre dossier restitué ne peut compenser l’absence d’un dossier demandé. [Exécution](../../tools/archive_migration.py) · [Analyse](../../tools/archive_study_summary.py)

## Reproduire la comparaison

Le [script de l’étude](../../tools/run_archive_study.sh) produit un seul corpus avec le moteur historique. À chaque répétition, il exécute les deux configurations dans des processus distincts sur les mêmes fichiers chiffrés. Le répertoire de résultats contient les cinq rapports et les observations CSV de l’essai initial à sa racine, puis ceux des dossiers imposés dans `required-records/`. Chaque série de cinq rapports doit s’accorder sur les issues par objet et les compteurs avant la comparaison.

Depuis la racine du dépôt, sur les résultats d’une exécution complète, la commande suivante restitue les identifiants désignés lisibles dans les deux scénarios, les décomptes de récupération et les octets écrits dans chaque configuration. [Analyse appariée](../../tools/archive_priority_comparison.py)

```sh
python -m tools.archive_priority_comparison \
    ../aimer-archive-results/run-1.json \
    ../aimer-archive-results/required-records/run-1.json
```
