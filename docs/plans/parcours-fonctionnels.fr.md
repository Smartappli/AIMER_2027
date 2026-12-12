# Parcours de recherche dans le catalogue et l’atelier

## Plan de livraison

La revue du 11 décembre 2026 part de deux opérations observables dans le portail. Pour comparer U-Net et U-Net++, le lecteur devait ouvrir les fiches séparément. Dans l’éditeur, il pouvait rouvrir un masque PNG, mais devait redessiner ses cadres après avoir fermé l’onglet. La première priorité concerne l’interprétation des résultats scientifiques. La seconde concerne la reprise du travail déjà effectué.

| Priorité | Parcours à livrer | Critère de recette |
| --- | --- | --- |
| 1 | Lire côte à côte les mesures publiées pour plusieurs modèles dans le même contexte expérimental. | La recherche des U-Net conserve les trois lignes ASU–Mayo et distingue le Dice moyen de l’IoU moyenne sur CVC-ColonDB. Chaque valeur renvoie à sa page source. |
| 2 | Rouvrir dans l’éditeur les cadres de comptage exportés au format YOLO. | L’aller-retour sur une image synthétique conserve les cadres. Le lecteur peut annuler le remplacement. Une erreur sur la dernière ligne préserve aussi les cadres précédents et le masque. |
| 3 | Emporter la fiche publique revue pour un modèle et une étude. | Depuis le catalogue français, ouvrir deux fiches du même modèle et obtenir deux fichiers JSON distincts, avec valeurs, passages, pages et champs non documentés. Vérifier l’empreinte sur les octets téléchargés. |
| 4 | Interpréter les écarts dans l’historique de validation d’un établissement. | Sur deux exécutions, distinguer la différence avec la référence courante de la différence avec le candidat précédent. Une quarantaine sans empreinte de politique doit rester consultable. |

### Comparaison des résultats publiés

*Metrics Reloaded* décrit comment la tâche et les caractéristiques des données orientent le choix des métriques. Les items 20, 28, 29 et 37 de CLAIM 2024 portent notamment sur l’indépendance des partitions, la mesure des performances et l’incertitude. Pour AIMER, cela motive un regroupement limité à une même étude, une même édition et une même colonne de tableau. Le projet conserve les variantes et la précision publiée. Un classement global ou une estimation de performance sur les patients d’un établissement demanderait d’autres données. [Maier-Hein et al., Nature Methods, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/) · [Tejani et al., CLAIM 2024](https://rsna.github.io/claim/checklist.html)

Le tableau 3 de Zhou et al. donne, pour les polypes ASU–Mayo, une IoU de 30,08 % pour U-Net, de 33,45 % pour UNet++ sans supervision profonde et de 32,12 % avec supervision profonde. Le tableau 2 de Fan et al. donne, sur ColonDB, un Dice moyen de 0,512 pour U-Net et de 0,483 pour U-Net++. Ces cellules servent de cas de recette indépendants de l’ordre des résultats de recherche. [Zhou et al., version 1, p. 7](https://arxiv.org/pdf/1807.10165v1#page=7) · [Fan et al., version 4, p. 7](https://arxiv.org/pdf/2006.11392v4#page=7)

Le tableau du portail reprend l’ordre des lignes publiées. Sa légende identifie l’étude, la métrique et la page commune aux valeurs. Les en-têtes HTML associent chaque cellule à son modèle et à sa colonne lors de la lecture avec une technologie d’assistance. [W3C WAI, légendes de tableaux](https://www.w3.org/WAI/tutorials/tables/caption-summary/) · [W3C WAI, en-têtes de tableaux](https://www.w3.org/WAI/tutorials/tables/one-header/)

La recherche générale par nom de modèle présente les colonnes comparables des résultats. Une question structurée sur le Dice et la validation externe limite le tableau aux études retenues pour ces critères et à la métrique demandée. Pour les deux U-Net, cette requête aboutit au Dice moyen sur CVC-ColonDB.

### Reprise des cadres de comptage

Ultralytics documente une ligne par objet avec la classe, le centre et les dimensions du cadre en coordonnées normalisées. Un fichier d’étiquettes est facultatif pour une image sans objet. L’éditeur d’AIMER exporte déjà la classe 0. Relire le même format permet de reprendre cette annotation sur l’image correspondante. Le format ne contient ni identifiant de l’image ni dimensions en pixels. Le choix de l’image reste donc à la charge de l’annotateur. La validation du fichier entier avant remplacement et la possibilité d’annuler sont des choix de l’éditeur. [Ultralytics, format YOLO de détection](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

Pendant le décodage d’un PNG de remplacement, l’éditeur désactive les contrôles et rend le canevas inerte au pointeur et au clavier. Chaque lecture porte un identifiant local qui permet d’écarter un ancien résultat si l’utilisateur change de fichier entre-temps. Ce choix évite d’appliquer des cadres à l’image précédente. [HTML Living Standard, sous-arbres inertes](https://html.spec.whatwg.org/multipage/interaction.html#inert-subtrees)

Les critères ci-dessus vérifient des comportements du logiciel. Mesurer un gain de temps pour les annotateurs ou un effet sur la qualité des décisions nécessiterait une étude d’usage.

### Transmettre une fiche avec sa provenance

Le registre examiné pour cette étape contient huit fiches pour quatre modèles et cinq publications. Le lecteur doit pouvoir joindre une fiche à un protocole tout en conservant le lien entre le modèle, l’étude et l’édition de la publication. Le W3C recommande d’indiquer la provenance et la version des données. Sa recommandation Web Annotation décrit comment associer un extrait exact à une source. Le suffixe de version arXiv permet d’identifier le document cité. [Registre du catalogue](../../imaging/evidence/study-cards.json) · [W3C, bonnes pratiques 5 et 7](https://www.w3.org/TR/dwbp/) · [W3C, Text Quote Selector](https://www.w3.org/TR/annotation-model/#text-quote-selector) · [Identifiants arXiv](https://info.arxiv.org/help/arxiv_identifier.html)

Le format retenu est un fichier JSON UTF-8. La version du format indique comment lire la fiche. L’empreinte SHA-256 du PDF identifie les octets du document source. Celle du téléchargement identifie les octets de la fiche, qui peuvent changer après une correction éditoriale. Le fichier reprend les formulations anglaises du registre pour rester identique quelle que soit la langue du portail. La recherche de l’utilisateur, les documents de l’établissement et les observations automatiques produites depuis la revue restent hors de ce périmètre. [RFC 8259, encodage et type de média](https://www.rfc-editor.org/rfc/rfc8259#section-8.1)

L’adresse sert les fiches présentes dans le registre du déploiement. Après une correction qui retire une ancienne fiche, son ancienne adresse peut répondre 404. Pour archiver une citation, conserver le fichier téléchargé et son empreinte avec le protocole.

### Lire deux différences de performance

Le propriétaire de l’établissement peut comparer un candidat à la référence du même examen ou au candidat d’une exécution antérieure. Le premier calcul demande les deux mesures de l’examen. Le second demande un précédent pour le même profil, le même site, le même appareil, la même métrique et la même politique de validation. Ces deux définitions sont des choix du projet. Les items 28 et 37 de CLAIM 2024 demandent de préciser les métriques et les résultats par partition des données. Le tableau nomme donc les quantités soustraites et identifie leurs en-têtes pour rendre le calcul lisible. [CLAIM 2024](https://rsna.github.io/claim/checklist.html) · [W3C WAI, tableaux avec en-têtes de lignes et de colonnes](https://www.w3.org/WAI/tutorials/tables/two-headers/)

Le tableau ordonne les exécutions par date de création de la tâche et les départage par identifiant si deux dates coïncident. Lorsque des tâches tournent en parallèle, leur ordre de fin peut différer de cet ordre de création.

## Rejouer la recette

1. Dans le [catalogue](../fr/knowledge.md), sélectionner la segmentation et rechercher `unet`. Repérer les trois tableaux de comparaison, suivre leur légende vers la page 7 des publications et rapprocher les valeurs des lignes des auteurs. Les [tests du catalogue](../../imaging/tests/test_metric_comparisons.py) vérifient aussi les fiches anciennes et les situations où les résultats doivent rester séparés.
2. Dans l’[éditeur d’annotations](../fr/image-annotation.md), ouvrir l’image d’exemple, dessiner un masque et deux cadres, puis exporter les cadres. Rouvrir le fichier sur la même image et contrôler les positions et le masque. Essayer ensuite un fichier dont la deuxième ligne est invalide, puis un fichier vide. Le [test navigateur](../../tools/browser_queue.py) exerce le remplacement, le refus et l’annulation sur une installation de test. Les [commandes de recette native](../fr/native-platforms.md) précisent les dépendances.
3. Dans une fiche publique revue, copier l’adresse du lien de téléchargement, puis enregistrer le fichier sous `fiche.json`. Sous PowerShell, exécuter `(Get-FileHash -Algorithm SHA256 -LiteralPath fiche.json).Hash.ToLowerInvariant()`. Sous Linux, exécuter `sha256sum fiche.json`. Comparer le résultat aux 64 caractères hexadécimaux de l’adresse. Pour vérifier une valeur publiée, ouvrir ensuite le lien paginé dans le champ `metrics` de la fiche.
4. En tant que propriétaire, ouvrir l’[historique de validation](../fr/model-validation.md). Pour une référence synthétique de 0,770, un candidat passé de 0,860 à 0,890 donne un écart de 0,120 avec la référence et de 0,030 avec le candidat précédent. Suivre les liens des deux exécutions. Vérifier également qu’une référence absente reste signalée et qu’un changement de politique démarre une nouvelle série. Les [tests du portail](../../website/test_release.py) couvrent ces données partielles et les accès par établissement.
