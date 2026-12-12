# Audit d’accessibilité du portail et de ses parcours

L’audit du 12 décembre 2026 prend pour référence les critères A et AA de WCAG 2.2. L’état initial du portail correspond au commit `6660cf7`. Les vérifications portent sur un établissement et des données fictifs. L’échantillon combine les écrans, des états d’erreur et des interactions qui changent le contenu de la page. [WCAG 2.2, recommandation du W3C](https://www.w3.org/TR/WCAG22/) · [Méthode d’évaluation par échantillon de la WAI](https://www.w3.org/WAI/test-evaluate/conformance/wcag-em/)

## Consignes des formulaires

Sur l’invitation, les deux champs de mot de passe exposaient `aria-describedby` mais aucun des deux identifiants de consigne ne figurait dans la page. En navigation de champ en champ, les règles de création du mot de passe et la consigne de confirmation manquaient dans la description accessible. Les éléments qui affichent ces textes portent désormais les identifiants générés par Django. Après une confirmation erronée, le champ garde sa consigne et le message d’erreur associé. [WCAG 1.3.1, information et relations](https://www.w3.org/WAI/WCAG22/Understanding/info-and-relationships.html)

Dans le catalogue, les consignes de confidentialité de la question locale et des mots-clés destinés aux services bibliographiques étaient affichées sous les champs. Chacun possède désormais une description accessible distincte qui reprend sa propre consigne visible. Pour vérifier ce point, placer le focus sur chaque champ et examiner sa description dans l’arbre d’accessibilité. [Technique ARIA1 du W3C](https://www.w3.org/WAI/WCAG22/Techniques/aria/ARIA1)
