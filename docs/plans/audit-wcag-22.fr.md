# Audit d’accessibilité du portail et de ses parcours

L’audit du 12 décembre 2026 prend pour référence les critères A et AA de WCAG 2.2. L’état initial du portail correspond au commit `6660cf7`. Les vérifications portent sur un établissement et des données fictifs. L’échantillon combine les écrans, des états d’erreur et des interactions qui changent le contenu de la page. [WCAG 2.2, recommandation du W3C](https://www.w3.org/TR/WCAG22/) · [Méthode d’évaluation par échantillon de la WAI](https://www.w3.org/WAI/test-evaluate/conformance/wcag-em/)

## Consignes des formulaires

Sur l’invitation, les deux champs de mot de passe exposaient `aria-describedby` mais aucun des deux identifiants de consigne ne figurait dans la page. En navigation de champ en champ, les règles de création du mot de passe et la consigne de confirmation manquaient dans la description accessible. Les éléments qui affichent ces textes portent désormais les identifiants générés par Django. Après une confirmation erronée, le champ garde sa consigne et le message d’erreur associé. [WCAG 1.3.1, information et relations](https://www.w3.org/WAI/WCAG22/Understanding/info-and-relationships.html)

Dans le catalogue, les consignes de confidentialité de la question locale et des mots-clés destinés aux services bibliographiques étaient affichées sous les champs. Chacun possède désormais une description accessible distincte qui reprend sa propre consigne visible. Pour vérifier ce point, placer le focus sur chaque champ et examiner sa description dans l’arbre d’accessibilité. [Technique ARIA1 du W3C](https://www.w3.org/WAI/WCAG22/Techniques/aria/ARIA1)

## Contraste, clavier et largeur de lecture

| État contrôlé | Avant | Après |
| --- | --- | --- |
| Contour du focus sur blanc / sur le fond clair du portail | 2,84:1 / 2,66:1 | 6,64:1 / 6,23:1 |
| Bord d’un champ de saisie vide sur blanc | 2,88:1 | 4,38:1 |
| Largeur de la page pour une fenêtre de 320 pixels CSS, formulaire d’une source documentaire | 350 px | 320 px |
| Même mesure, exercice de comparaison des trois essais | 340 px | 320 px |
| Même mesure, activité avec une action d’étude et son horodatage | 339 px | 320 px |

Les rapports de contraste sont calculés à partir des couleurs sRGB. L’indicateur garde sa couleur ambre dans l’en-tête sombre, où le rapport atteint 4,11:1. À faible largeur, les colonnes des formulaires peuvent rétrécir et les longues valeurs des tableaux simples passent à la ligne. Les tableaux de mesures qui nécessitent deux dimensions conservent leur défilement local. [WCAG 1.4.11, contraste non textuel](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) · [WCAG 1.4.10, redistribution](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)

Dans l’historique de validation vide, le tableau mesurait 533 pixels pour une région visible de 294 pixels. axe signalait une zone défilante sans point d’entrée clavier explicite. Chrome 156 permettait déjà de l’atteindre par tabulation. Le conteneur possède désormais un nom accessible et un point de tabulation HTML explicite, également repris pour l’historique des contributions à une étude. Au clavier, atteindre la région avec Tab, utiliser les flèches horizontales pour consulter les dernières colonnes, puis poursuivre avec Tab. [WCAG 2.1.1, clavier](https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html)

## Annotation et exercice de comptage

Pour tracer un cadre au pointeur, il fallait maintenir le bouton et glisser jusqu’au coin opposé. Deux clics dans le mode initial créaient deux cadres d’un pixel. Le nouvel outil permet deux clics ou deux pressions tactiles successives, avec une consigne après le premier coin et une commande d’annulation. Le glisser et la commande au clavier restent disponibles. La régression compare les coordonnées YOLO exportées pour le même rectangle obtenu avec la souris, le tactile et le glisser. [WCAG 2.5.7, mouvements de glissement](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html)

Dans l’exercice de comptage, la forme d’un symbole distinguait objet annoté et arrière-plan, tandis qu’un contour signalait les détections. Chaque cellule contenant un score expose aussi ces deux informations en texte dans l’arbre d’accessibilité. Le statut suit le seuil choisi par l’utilisateur. Le titre du tableau et le libellé du seuil ont été corrigés dans les quatre langues du portail. [WCAG 1.1.1, contenu non textuel](https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html) · [WCAG 3.1.2, langue d’un passage](https://www.w3.org/WAI/WCAG22/Understanding/language-of-parts.html)

## Installateur graphique

L’essai utilise le véritable assistant local et simule l’opération de déploiement. Dans les paramètres avancés, les trois boutons de sélection de chemin avaient le même nom accessible « Parcourir… ». Le lecteur trouvait également le texte du bouton et la consigne dans le nom du champ de dossier. Chaque bouton annonce désormais le champ qu’il renseigne et la consigne du dossier est lue comme une description. [WCAG 2.4.6, titres et étiquettes](https://www.w3.org/WAI/WCAG22/Understanding/headings-and-labels.html)

Avec un long nom de sous-dossier, la liste demandait 514 pixels pour 245 pixels disponibles. Le texte passe désormais à la ligne dans ces 245 pixels. Ouvrir un sous-dossier avec Entrée déplaçait le focus sur le corps du document au remplacement de la liste. Il rejoint maintenant le champ de chemin du dialogue, puis le champ de destination après sélection. Le titre du résultat est également renseigné avant de recevoir le focus. [WCAG 2.4.3, ordre du focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html) · [Tests de l’installateur](../../tools/browser_installer.py)

Sur l’en-tête sombre de l’installateur, le contraste de l’indicateur de focus passe de 2,47:1 à 6,27:1. Sur fond blanc, la bordure des champs passe de 2,36:1 à 4,38:1 et le texte indicatif de 4,45:1 à 4,90:1. Le seuil pertinent est de 3:1 pour les contours et de 4,5:1 pour ce texte de taille normale. [WCAG 1.4.3, contraste du texte](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG 1.4.11, contraste non textuel](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)
