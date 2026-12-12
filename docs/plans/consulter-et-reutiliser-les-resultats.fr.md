# Consulter et réutiliser les résultats du portail

L’examen du portail au commit `3331281` a fait ressortir les trois premières opérations. Les deux premières concernent le propriétaire qui suit un modèle. Les deux suivantes permettent aux membres des hôpitaux invités de réutiliser les résultats d’une évaluation. La quatrième est apparue en vérifiant le retour du fichier exporté vers le tableau du portail.

| Priorité | Situation observée | Critère de recette |
| --- | --- | --- |
| 1. Ouvrir le bon compte rendu | Dans l’archive des traitements, un modèle examiné donne accès à une fiche JSON-LD. Les motifs de quarantaine et les actions du propriétaire se trouvent dans l’historique HTML. | Depuis une ligne de l’archive, ouvrir directement le compte rendu du même UUID, y compris pour un modèle en quarantaine. Un traitement sans rapport ne propose pas ce lien. |
| 2. Dater une décision | La date connue dans la fiche est celle de création du traitement. Le portail ne conserve pas l’heure à laquelle il a accepté le rapport. | Distinguer à l’écran et dans l’export la création du traitement et l’enregistrement de la décision. Une nouvelle transmission du même rapport conserve la première date. Un ancien rapport à la date inconnue l’indique à l’écran. |
| 3. Réutiliser les résultats d’un vote | Après les trois votes, le tableau affiche deux moyennes par méthode. Il faut les recopier pour les analyser ailleurs. | Télécharger un CSV de deux lignes après clôture, avec les mêmes moyennes que le tableau. Vérifier le refus avant clôture et depuis un établissement extérieur au panel. |
| 4. Retrouver l’origine d’un export | Le CSV identifie l’évaluation commune aux trois sites. Chaque site consulte le tableau depuis une invitation dont l’identifiant lui est propre. | Copier le champ `panel_id` du CSV dans le filtre des évaluations et rouvrir le tableau depuis l’invitation de son établissement. Rechercher un identifiant valide mais étranger à l’établissement doit aboutir à une liste vide. |

## Choix techniques et sources

**Navigation.** Le critère WCAG 2.2 2.4.4 demande qu’on puisse déterminer la destination d’un lien à partir de son texte ou de son contexte. Deux libellés distincts dans la ligne du traitement permettent de choisir entre la lecture dans le portail et la fiche structurée. Le lien HTML reprend l’ancre du compte rendu existant. [W3C, comprendre la fonction d’un lien dans son contexte](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

**Chronologie.** Schema.org définit `dateCreated` relativement au document ou à la ressource décrite. Dans AIMER, l’ouverture du traitement, l’acceptation du rapport et la prise en charge éventuelle d’une quarantaine sont trois événements différents. Le document du rapport dans la fiche JSON-LD est l’endroit où indiquer sa première consignation par le portail. La date d’une décision antérieure à cette mesure ne peut pas être déduite de la création du traitement. [Schema.org, dateCreated](https://schema.org/dateCreated) · [Schema.org, DigitalDocument](https://schema.org/DigitalDocument)

**Réutilisation.** La bonne pratique 12 du W3C recommande les formats standardisés lisibles par machine. La RFC 4180 décrit la structure des enregistrements CSV et le type `text/csv`. Dans AIMER, l’export du tableau clos reprend le calcul existant, utilise les identifiants stables des méthodes et précise le nombre d’hôpitaux. Ce périmètre permet de vérifier les moyennes en conservant la confidentialité des bulletins. [W3C, Data on the Web Best Practices](https://www.w3.org/TR/dwbp/#MachineReadable) · [IETF, RFC 4180, sections 2 et 3](https://www.rfc-editor.org/rfc/rfc4180)

**Retour à l’original.** La RFC 9562 précise qu’un UUID ne doit pas servir de preuve d’autorisation. Le portail recherche donc l’identifiant du CSV parmi les évaluations déjà accessibles au site connecté. Le même fichier peut servir aux trois établissements, chacun retrouvant son propre bulletin. [IETF, RFC 9562, section 8](https://www.rfc-editor.org/rfc/rfc9562#section-8)

## Reproduire les vérifications

- Dans le parcours Chrome en français, le propriétaire suit le lien d’un modèle en quarantaine depuis l’archive. Le test compare les deux dates de la fiche aux dates enregistrées dans la base. Pour les rapports anciens, le test Django vérifie que renvoyer le rapport conserve l’heure inconnue. [Parcours Chrome](../../tools/browser_queue.py) · [Tests de diffusion](../../website/test_release.py)
- Pour l’évaluation, le test Chrome soumet le troisième bulletin, lit le CSV téléchargé et utilise l’identifiant du fichier pour retrouver le tableau, avec JavaScript désactivé. Les tests Django comparent les octets reçus par les trois sites et vérifient le refus des accès extérieurs. [Tests des évaluations](../../website/test_evaluations.py)
