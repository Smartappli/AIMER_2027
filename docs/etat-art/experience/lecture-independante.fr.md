# Lecture indépendante de 24 images de développement

Traiter les images dans l’ordre de `readings.csv`. Ouvrir le JPEG au format natif et tracer le contour du tissu polypoïde visible. Inclure toutes les lésions visibles dans le même masque binaire et suivre la limite visible de chaque lésion. Pour une zone masquée, conserver uniquement la partie visible. Indiquer dans la colonne `reason` les incertitudes de bord utiles à l’adjudication. Travailler sans consulter les masques publiés, les sorties des modèles ou la lecture du collègue.

Enregistrer le PNG opaque, de même largeur et hauteur que l’original, dans `masks/` sous le nom du cas. Les valeurs 0 et 255 correspondent au fond et au premier plan. Un masque entièrement noir est une décision explicite d’absence de lésion visible. Saisir `complete` dans la colonne `status` après export. Pour une image inexploitable, saisir `unreadable` et le motif. Laisser `pending` pour une image encore à lire. Retourner la feuille et les masques au coordinateur.

Images utilisées dans les conditions de recherche de Kvasir-SEG. [Jha et al., MMM 2020](https://doi.org/10.1007/978-3-030-37734-2_37) · [Conditions des auteurs](https://datasets.simula.no/kvasir-seg/)
