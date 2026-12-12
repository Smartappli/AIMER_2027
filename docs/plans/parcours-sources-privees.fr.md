# Retrouver, citer et retirer une source privée

Au commit `3331281`, la recherche privée par question et les citations par passage fonctionnent déjà. Trois tâches restent difficiles pour le lecteur ou le gestionnaire qui travaille directement dans une base documentaire.

| Priorité | Situation observée | Critère de vérification |
| --- | --- | --- |
| 1. Parcourir l’inventaire | La liste présente tous les titres actifs de la base sur une seule page. | Pouvoir choisir les textes ou les PDF, puis parcourir les résultats par pages de 20. Deux sources de même titre conservent leur ordre. Les éditions remplacées et les documents retirés restent exclus de l’inventaire. |
| 2. Citer depuis une notice | Chaque paragraphe possède une ancre utilisée dans les résultats de recherche, mais le numéro affiché dans la notice ne permet pas de copier le lien. | Suivre ou copier le lien d’un passage sans JavaScript. Pour un PDF, ouvrir la page de l’édition citée quand l’index en a enregistré le numéro physique. Une page inconnue reste inconnue. |
| 3. Vérifier la portée d’un retrait | Le bouton de l’inventaire retire immédiatement la source. Pour un PDF versionné, l’opération porte sur la série dans cette base. | Voir le titre et la portée avant de confirmer. L’ouverture et l’annulation de la confirmation conservent les sources. Seul un gestionnaire autorisé peut confirmer le retrait. |

## Choix techniques

**Inventaire.** Le composant de pagination du GOV.UK Design System vise les listes de résultats longues. Dans AIMER, la taille de 20 est un choix de présentation local. Le filtre de format et la page suffisent à construire le lien de navigation. La question posée au moteur de recherche privé continue d’être envoyée par formulaire POST. [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)

**Citation.** La RFC 3986 décrit le rôle des fragments d’URI et la RFC 8118 définit le paramètre de page d’un PDF. Le numéro de passage renvoie au texte dans la notice. Le numéro de page physique provient de l’index de cette édition. Deux passages peuvent donc renvoyer à une même page. L’adresse de la notice identifie la source et sa base, et son ouverture est soumise aux droits du lecteur. [IETF, RFC 3986, section 3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5) · [IETF, RFC 8118, section 3](https://www.rfc-editor.org/rfc/rfc8118#section-3)

**Retrait.** Le critère WCAG 2.2 3.3.4 prévoit plusieurs moyens de prévenir les erreurs lors de la suppression de données contrôlées par l’utilisateur, dont la confirmation. AIMER retient une étape de relecture, car le retrait efface le contenu conservé et les passages utilisés dans les citations. La confirmation indique si d’autres éditions sont concernées. [W3C, WCAG 2.2, prévention des erreurs](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)
