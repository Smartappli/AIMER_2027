window.MORE_TEXT = {
  "en": {
    "planes": [
      "Compare three depths",
      "Choose the plane with the most pixels at intensity 128 or higher. All three planes use the same brightness scale.",
      "Compare the pixel counts as you switch planes. A few very bright spots can draw your eye away from a larger bright area.",
      "Plane 1 at depth 34 has 21,734 pixels at or above 128. Planes 0 and 2 have 7,057 and 8,547 respectively."
    ],
    "tiles": [
      "Keep the rectangle in one tile",
      "Find the smallest available overlap that fits the entire marked rectangle into a single tile of the Hubble image.",
      "Each tile spans 704 pixels. Subtract the overlap to find where the next tile starts. The rectangle starts at pixel 608.",
      "With 96 pixels of overlap, the second tile starts at 704 − 96 = 608 and covers the whole rectangle. At 48 pixels it starts at 656, missing the left edge."
    ],
    "boxes": [
      "Shift the box around the cup",
      "Find the largest shift to the right that meets the IoU threshold of 0.50 and falls short of 0.75.",
      "IoU is the area where the boxes overlap divided by the total area they cover. A value exactly on the threshold counts as a match.",
      "At 80 pixels, the boxes share 160 pixels of width across a total span of 320. The IoU is exactly 0.50. At 90 pixels, the box fails both tests."
    ],
    "agreement": [
      "Find the one disputed tile",
      "Two simulated readings use the fraction of black pixels in each tile. A marks a tile positive at 20% or more. Set B’s threshold so they disagree on exactly one tile.",
      "Look for a tile whose black coverage lies between the two thresholds. Count the tiles from left to right, row by row.",
      "Set B to 30%. Tile 10 is about 28.7% black, so only A marks it positive. The readings agree on 15 of 16 tiles. Agreement alone cannot tell us which rule is right."
    ],
    "coverage": [
      "Complete the seven classes",
      "Give every image a label and make sure all seven classes appear. Each swatch shows the mean colour of a 3 × 3 pixel region.",
      "Check both the number of labelled images and the list of classes. An entire class can be missing even when every image has a label.",
      "Restore the “window” label and add the labelled “grass” sample. The first step gives all six existing images a label. The second brings in the seventh class."
    ],
    "federated": [
      "Give two sites equal weight",
      "Each island represents a simulated site. Withdraw one site and give each remaining site 50% of the total weight.",
      "Compare the two sample counts. The cap limits each site’s weight to the combined count of the other active sites.",
      "Withdraw any one site and turn on the cap. For example, without Biscoe, Dream and Torgersen have 124 and 52 records. Each gets a weight of 52, so each contributes 50%."
    ],
    "quorum": [
      "Trigger quarantine with two alerts",
      "Find the highest whole-number tolerance that leaves exactly two sites raising an alert. Set the quorum so those alerts trigger quarantine.",
      "Compare each observation with the simulated prediction of 4. A site raises an alert only when the absolute error exceeds the tolerance.",
      "Set the tolerance to 1 and the quorum to 2. Changping’s error of 1 is allowed. Gucheng and Dongsi have errors of 2 and 5, so their two alerts reach the quorum."
    ],
    "topic": [
      "Build a public search query",
      "Choose the three English terms for segmenting nuclei in a microscopy image. Check the query offline. Nothing is sent.",
      "One word outside the public vocabulary blocks the entire query. Look for the fictional code among the choices.",
      "Select “microscopy nuclei segmentation” and clear ALPHA_17. With the code included, the public query stays empty even if all three other terms are allowed."
    ]
  },
  "fr": {
    "planes": [
      "Comparez trois profondeurs",
      "Choisissez le plan qui compte le plus de pixels d’intensité supérieure ou égale à 128. Les trois plans utilisent la même échelle d’intensité.",
      "Comparez les nombres de pixels en passant d’un plan à l’autre. Quelques points très lumineux peuvent détourner le regard d’une zone claire plus étendue.",
      "Le plan 1, à la profondeur 34, compte 21 734 pixels d’intensité au moins égale à 128. Les plans 0 et 2 en comptent respectivement 7 057 et 8 547."
    ],
    "tiles": [
      "Gardez le rectangle dans une seule tuile",
      "Choisissez le plus petit recouvrement proposé qui permet de garder tout le rectangle marqué dans une seule tuile de l’image de Hubble.",
      "Une tuile mesure 704 pixels de côté. Soustrayez le recouvrement pour trouver le début de la tuile suivante. Le rectangle commence au pixel 608.",
      "Avec 96 pixels de recouvrement, la deuxième tuile commence à 704 − 96 = 608 et contient tout le rectangle. Avec 48 pixels, elle commence à 656 et laisse de côté le bord gauche."
    ],
    "boxes": [
      "Décalez le cadre de la tasse",
      "Trouvez le plus grand décalage vers la droite qui satisfait le seuil d’IoU de 0,50 tout en restant sous celui de 0,75.",
      "L’IoU est le rapport entre la surface commune aux deux cadres et la surface totale qu’ils couvrent. Une valeur égale au seuil suffit.",
      "À 80 pixels de décalage, les cadres se recouvrent sur 160 pixels de large et s’étendent au total sur 320 pixels. L’IoU vaut exactement 0,50. À 90 pixels, aucun des deux seuils n’est atteint."
    ],
    "agreement": [
      "Repérez l’unique désaccord",
      "Deux lectures simulées se fondent sur la proportion de pixels noirs par tuile. A classe une tuile comme positive à partir de 20 %. Réglez le seuil de B pour obtenir un seul désaccord.",
      "Cherchez une tuile dont la proportion de noir se situe entre les deux seuils. Comptez les tuiles de gauche à droite, ligne par ligne.",
      "Réglez B sur 30 %. Seule A classe la tuile 10 comme positive avec ses 28,7 % de pixels noirs. Les lectures concordent dans 15 cas sur 16. Cet accord ne dit pas quelle règle est juste."
    ],
    "coverage": [
      "Réunissez les sept classes",
      "Attribuez une étiquette à chaque image et vérifiez que les sept classes sont représentées. Chaque carré montre la couleur moyenne d’une zone de 3 × 3 pixels.",
      "Vérifiez le nombre d’images étiquetées et la liste des classes. Même si chaque image porte une étiquette, une classe entière peut manquer.",
      "Rétablissez l’étiquette « window » et ajoutez l’exemple étiqueté « grass ». La première action suffit à étiqueter les six images présentes. La seconde apporte la septième classe."
    ],
    "federated": [
      "Donnez le même poids à deux sites",
      "Chaque île représente un site simulé. Retirez un site et faites en sorte que chacun des deux autres représente 50 % du poids total.",
      "Comparez les deux effectifs. Le plafonnement limite le poids de chaque site à l’effectif total des autres sites actifs.",
      "Retirez le site de votre choix et activez le plafonnement. Par exemple, sans Biscoe, il reste 124 observations pour Dream et 52 pour Torgersen. Chaque site reçoit un poids de 52, soit 50 % du total."
    ],
    "quorum": [
      "Déclenchez la quarantaine avec deux alertes",
      "Trouvez la plus grande tolérance entière pour laquelle exactement deux sites donnent l’alerte. Réglez le quorum pour que ces deux alertes déclenchent la mise en quarantaine.",
      "Comparez chaque observation à la prédiction simulée de 4. Un site donne l’alerte uniquement si l’erreur absolue dépasse la tolérance.",
      "Réglez la tolérance sur 1 et le quorum sur 2. L’erreur de 1 à Changping reste acceptable. Avec des erreurs de 2 et 5, Gucheng et Dongsi déclenchent les deux alertes requises."
    ],
    "topic": [
      "Composez une requête publique",
      "Choisissez les trois termes anglais pour la segmentation des noyaux sur une image de microscopie. La vérification se fait hors ligne, sans aucun envoi.",
      "Un seul mot absent du vocabulaire public bloque toute la requête. Repérez le code fictif parmi les choix.",
      "Sélectionnez les trois mots « microscopy nuclei segmentation » et décochez ALPHA_17. La présence du code suffit à bloquer la requête publique malgré les trois termes autorisés."
    ]
  },
  "nl": {
    "planes": [
      "Vergelijk drie dieptes",
      "Kies het vlak met de meeste pixels met een intensiteit van minstens 128. Voor alle drie de vlakken geldt dezelfde intensiteitsschaal.",
      "Vergelijk de aantallen pixels terwijl u tussen de vlakken wisselt. Een paar felle punten kunnen de aandacht afleiden van een groter licht gebied.",
      "Vlak 1 op diepte 34 telt 21.734 pixels met een intensiteit van minstens 128. Vlak 0 telt er 7.057 en vlak 2 telt er 8.547."
    ],
    "tiles": [
      "Houd de rechthoek binnen één tegel",
      "Kies de kleinste beschikbare overlap waarbij de gemarkeerde rechthoek in het Hubble-beeld volledig binnen één tegel past.",
      "Een tegel is 704 pixels breed. Trek de overlap daarvan af om te zien waar de volgende tegel begint. De rechthoek begint bij pixel 608.",
      "Bij 96 pixels overlap begint de tweede tegel bij 704 − 96 = 608 en past de hele rechthoek erin. Bij 48 pixels overlap begint die tegel bij 656 en valt de linkerrand erbuiten."
    ],
    "boxes": [
      "Verschuif het kader rond het kopje",
      "Zoek de grootste verschuiving naar rechts waarbij de IoU de drempel van 0,50 haalt en onder 0,75 blijft.",
      "De IoU is de oppervlakte van de overlap gedeeld door de totale oppervlakte die beide kaders samen beslaan. Een waarde precies op de drempel volstaat.",
      "Bij een verschuiving van 80 pixels overlappen de kaders elkaar over 160 pixels van de totale breedte van 320 pixels. De IoU is precies 0,50. Bij 90 pixels haalt u geen van beide drempels."
    ],
    "agreement": [
      "Vind de enige afwijkende tegel",
      "In deze simulatie noemt A een tegel positief vanaf 20% zwarte pixels. Stel de drempel voor B zo in dat A en B bij precies één tegel van oordeel verschillen.",
      "Zoek een tegel waarvan het percentage zwart tussen beide drempels ligt. Tel de tegels per rij van links naar rechts.",
      "Stel B in op 30%. Tegel 10 is voor ongeveer 28,7% zwart. Alleen A vindt die tegel positief. A en B zijn het bij 15 van de 16 tegels eens. Dat zegt nog niets over de juistheid van de regels."
    ],
    "coverage": [
      "Vul de zeven klassen aan",
      "Geef elk beeld een label en zorg dat alle zeven klassen voorkomen. Elk kleurvlak toont de gemiddelde kleur van een gebied van 3 × 3 pixels.",
      "Controleer het aantal beelden met een label en de lijst met klassen. Zelfs als alle beelden een label hebben, kan er een hele klasse ontbreken.",
      "Herstel het label ‘window’ en voeg het voorbeeld met het label ‘grass’ toe. Na de eerste stap hebben alle zes aanwezige beelden een label. De tweede stap voegt de zevende klasse toe."
    ],
    "federated": [
      "Laat twee locaties even zwaar meetellen",
      "Elk eiland stelt een locatie in de simulatie voor. Laat één locatie weg en geef elk van de twee andere locaties 50% van het totale gewicht.",
      "Vergelijk de aantallen waarnemingen. De bovengrens voor het gewicht van een locatie is het totale aantal waarnemingen op de andere actieve locaties.",
      "Laat een locatie naar keuze weg en schakel de bovengrens in. Zonder Biscoe blijven bijvoorbeeld 124 waarnemingen op Dream en 52 op Torgersen over. Beide locaties krijgen een gewicht van 52, dus elk 50%."
    ],
    "quorum": [
      "Start de quarantaine met twee meldingen",
      "Zoek de hoogste tolerantie in hele getallen waarbij precies twee locaties een melding geven. Stel het quorum zo in dat die twee meldingen de quarantaine activeren.",
      "Vergelijk elke waarneming met de gesimuleerde voorspelling van 4. Een locatie geeft alleen een melding als de absolute fout groter is dan de tolerantie.",
      "Stel de tolerantie in op 1 en het quorum op 2. De fout van 1 in Changping is toegestaan. Met fouten van 2 en 5 geven Gucheng en Dongsi de twee vereiste meldingen."
    ],
    "topic": [
      "Maak een openbare zoekopdracht",
      "Kies de drie Engelse termen voor het segmenteren van celkernen in een microscopiebeeld. De controle gebeurt offline. Er wordt niets verzonden.",
      "Eén woord dat buiten de openbare woordenlijst valt, blokkeert de hele zoekopdracht. Zoek de fictieve code tussen de opties.",
      "Selecteer de drie woorden ‘microscopy nuclei segmentation’ en vink ALPHA_17 uit. Met de code blijft de openbare zoekopdracht leeg, ook al zijn de drie andere termen toegestaan."
    ]
  },
  "de": {
    "planes": [
      "Vergleichen Sie drei Tiefen",
      "Wählen Sie die Ebene mit den meisten Pixeln ab einer Intensität von 128. Für alle drei Ebenen gilt dieselbe Intensitätsskala.",
      "Vergleichen Sie beim Wechsel der Ebene die Pixelzahlen. Einzelne sehr helle Punkte können von einer größeren hellen Fläche ablenken.",
      "Ebene 1 in Tiefe 34 enthält 21.734 Pixel mit einer Intensität von mindestens 128. Auf Ebene 0 sind es 7.057 und auf Ebene 2 sind es 8.547."
    ],
    "tiles": [
      "Halten Sie das Rechteck in einer Kachel",
      "Wählen Sie die kleinste angebotene Überlappung, bei der das markierte Rechteck im Hubble-Bild vollständig in eine einzelne Kachel passt.",
      "Eine Kachel ist 704 Pixel breit. Ziehen Sie die Überlappung ab, um den Anfang der nächsten Kachel zu bestimmen. Das Rechteck beginnt bei Pixel 608.",
      "Bei 96 Pixeln Überlappung beginnt die zweite Kachel bei 704 − 96 = 608 und enthält das ganze Rechteck. Bei 48 Pixeln beginnt sie bei 656 und der linke Rand fehlt."
    ],
    "boxes": [
      "Verschieben Sie den Rahmen um die Tasse",
      "Finden Sie die größte Verschiebung nach rechts, bei der der IoU-Wert die Schwelle von 0,50 erreicht und unter 0,75 bleibt.",
      "Der IoU-Wert ist die gemeinsame Fläche beider Rahmen geteilt durch die insgesamt abgedeckte Fläche. Ein Wert genau auf der Schwelle genügt.",
      "Bei 80 Pixeln Verschiebung überlappen sich die Rahmen auf 160 Pixeln von insgesamt 320 Pixeln Breite. Der IoU-Wert beträgt genau 0,50. Bei 90 Pixeln wird keine der beiden Schwellen erreicht."
    ],
    "agreement": [
      "Finden Sie die einzige Abweichung",
      "In dieser Simulation bewertet A eine Kachel ab 20 % schwarzen Pixeln als positiv. Stellen Sie die Schwelle für B so ein, dass A und B bei genau einer Kachel zu unterschiedlichen Ergebnissen kommen.",
      "Suchen Sie eine Kachel, deren Schwarzanteil zwischen den beiden Schwellen liegt. Zählen Sie die Kacheln zeilenweise von links nach rechts.",
      "Stellen Sie B auf 30 %. Kachel 10 hat einen Schwarzanteil von etwa 28,7 %. Nur A bewertet sie als positiv. Die Übereinstimmung bei 15 von 16 Kacheln sagt nichts darüber aus, welche Regel richtig ist."
    ],
    "coverage": [
      "Vervollständigen Sie die sieben Klassen",
      "Versehen Sie jedes Bild mit einem Label und stellen Sie sicher, dass alle sieben Klassen vertreten sind. Jedes Farbfeld zeigt die mittlere Farbe eines Bereichs von 3 × 3 Pixeln.",
      "Prüfen Sie die Anzahl der Bilder mit Label und die Liste der Klassen. Auch wenn jedes Bild ein Label hat, kann eine ganze Klasse fehlen.",
      "Stellen Sie das Label „window“ wieder her und fügen Sie das Beispiel mit dem Label „grass“ hinzu. Nach dem ersten Schritt haben alle sechs vorhandenen Bilder ein Label. Der zweite Schritt ergänzt die siebte Klasse."
    ],
    "federated": [
      "Gewichten Sie zwei Standorte gleich",
      "Jede Insel steht für einen simulierten Standort. Lassen Sie einen Standort weg und geben Sie den beiden übrigen je 50 % des Gesamtgewichts.",
      "Vergleichen Sie die Anzahl der Beobachtungen. Die Obergrenze für das Gewicht eines Standorts ist die Summe der Beobachtungen aller anderen aktiven Standorte.",
      "Lassen Sie einen beliebigen Standort weg und aktivieren Sie die Obergrenze. Ohne Biscoe bleiben zum Beispiel 124 Beobachtungen auf Dream und 52 auf Torgersen. Beide erhalten ein Gewicht von 52 und damit je 50 %."
    ],
    "quorum": [
      "Lösen Sie die Quarantäne aus",
      "Finden Sie den größten ganzzahligen Toleranzwert, bei dem genau zwei Standorte eine Meldung abgeben. Stellen Sie das Quorum so ein, dass diese Meldungen die Quarantäne auslösen.",
      "Vergleichen Sie jeden Messwert mit der simulierten Vorhersage von 4. Ein Standort meldet nur dann eine Abweichung, wenn der absolute Fehler die Toleranz überschreitet.",
      "Stellen Sie die Toleranz auf 1 und das Quorum auf 2. Der Fehler von 1 in Changping ist zulässig. Gucheng und Dongsi liefern mit Fehlern von 2 und 5 die beiden erforderlichen Meldungen."
    ],
    "topic": [
      "Erstellen Sie eine öffentliche Suchanfrage",
      "Wählen Sie die drei englischen Begriffe für die Segmentierung von Zellkernen in einem Mikroskopbild. Die Prüfung erfolgt offline. Es wird nichts gesendet.",
      "Ein einziges Wort außerhalb der öffentlichen Wortliste blockiert die gesamte Anfrage. Suchen Sie in der Auswahl nach dem erfundenen Code.",
      "Wählen Sie die drei Wörter „microscopy nuclei segmentation“ aus und entfernen Sie das Häkchen bei ALPHA_17. Mit dem Code bleibt die öffentliche Suchanfrage leer, auch wenn die drei anderen Begriffe zulässig sind."
    ]
  }
};
