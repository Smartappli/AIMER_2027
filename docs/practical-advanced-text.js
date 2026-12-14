// Generated from advanced-labs.md by tools/lab_guides.py
window.ADVANCED_TEXT = {
    "fr": {
        "polarity": [
            "Retrouver les gris d’origine dans une image DICOM",
            "Dans cet exemple, chaque niveau de gris L de l’image HRF est enregistré sous la forme 255 − L. Choisissez la polarité et le décalage qui ramènent l’erreur absolue moyenne à zéro.",
            "Le lecteur de l’atelier ajoute d’abord le décalage. Avec MONOCHROME1, il change ensuite le signe. Suivez un pixel de valeur 38.",
            "Choisissez MONOCHROME1 et −255. Le pixel de valeur 38 est stocké à 217. Le décalage donne −38, puis le changement de signe restitue 38. On retrouve les niveaux 38 à 129 sur toute l’image."
        ],
        "geometry": [
            "Un masque de la bonne taille tombe-t-il au bon endroit ?",
            "Sur trois coupes de rein de souris, l’image et le masque font tous deux 160 × 160 × 3 voxels. Réglez l’espacement et l’origine sur l’axe x pour autoriser le comptage des voxels du masque.",
            "Le premier centre de voxel est à 0 µm et le dernier à 197,16 µm. Combien d’intervalles séparent 160 centres ?",
            "Réglez l’origine à 0 µm et l’espacement à 1,24 µm. Les 159 intervalles couvrent 197,16 µm. Les grilles coïncident et le masque compte 8 695 voxels sur les trois coupes."
        ],
        "occlusion": [
            "Quelle case éclaircit la photo de Chelsea quand on la cache ?",
            "Cachez une des neuf cases de la photo du chat. Essayez le noir puis la moyenne de chaque canal. Trouvez la plus forte hausse de luminosité moyenne de l’image.",
            "L’écart vaut le score initial moins le score après masquage. Cherchez donc la valeur la plus négative. Comptez les cases de gauche à droite, ligne par ligne.",
            "Remplacez la case 2, au milieu de la première ligne, par la moyenne de chaque canal. L’écart vaut environ −0,0062. Le remplacement éclaircit cette zone sombre. Avec du noir, les neuf écarts sont positifs."
        ],
        "inventory": [
            "Deux masques ont changé de place",
            "Comparez les exports B et C à la référence A. Tous comptent autant de pixels blancs sur deux extraits de rétine. Quel export a rompu les associations entre images et masques ?",
            "Comparez les empreintes des paires. Inverser l’ordre des lignes conserve chaque paire intacte.",
            "Choisissez C. Les masques de a et de b sont intervertis. L’empreinte change malgré un total identique de 23 391 pixels blancs. B inverse seulement l’ordre des lignes et conserve l’empreinte de A."
        ],
        "subjects": [
            "Huit observations, quatre personnes et une fuite de données",
            "Répartissez les deux observations en position assise des participants 3 et 5. Gardez quatre observations par groupe et ne laissez personne à la fois dans l’entraînement et dans le test.",
            "Retrouvez la ligne de marche de chaque personne. Un téléphone peut enregistrer plusieurs activités d’une même personne.",
            "Envoyez la ligne du participant 3 vers l’entraînement et celle du 5 vers le test. On obtient les participants 1 et 3 d’un côté, 5 et 6 de l’autre. Inverser ces choix donne aussi quatre lignes par groupe, mais deux personnes en commun."
        ],
        "bootstrap": [
            "Combien de fleurs faut-il pour passer sous un millimètre ?",
            "Prenez les 5, 10, 20 puis 50 premières fleurs Setosa du jeu Iris. Trouvez le plus petit effectif proposé qui ramène la largeur de l’intervalle bootstrap à 95 % de la longueur moyenne des pétales sous 1 mm.",
            "Soustrayez la borne basse de la borne haute. Les premières fleurs du fichier peuvent se ressembler davantage que les suivantes.",
            "Choisissez 50 fleurs. La moyenne vaut 14,64 mm et l’intervalle va de 14,16 à 15,10 mm, soit 0,94 mm de large. De 5 à 10 fleurs, la largeur passe au contraire de 1,20 à 1,30 mm."
        ],
        "protocol": [
            "Le meilleur score est-il comparable ?",
            "Sur les 178 vins, une règle prédit la classe 3 si la teneur en flavonoïdes multipliée par un facteur est inférieure au seuil. Retrouvez le rapport qui conserve les deux identifiants de référence.",
            "Comparez séparément les empreintes de la règle et du protocole. Un seul changement suffit pour rompre la comparaison.",
            "Choisissez le seuil 2 et le facteur 1. Les deux empreintes concordent et 146 réponses sont justes. Le facteur 2 donne 166 bonnes réponses au même seuil, mais modifie le protocole."
        ],
        "search": [
            "Retrouver le manchot sans écrire son nom",
            "L’index contient les caractéristiques de six animaux du jeu Zoo. Placez le manchot en tête avec une similarité cosinus supérieure à 0,90. Les noms sont exclus de la recherche.",
            "Essayez d’abord « plumes » et « aquatique ». Quel caractère distingue le manchot du canard dans ces données ?",
            "Choisissez « plumes, aquatique, prédateur ». Le manchot arrive en tête avec 0,965. Les deux premiers termes suffisent à le placer en tête, mais avec seulement 0,839."
        ]
    },
    "en": {
        "polarity": [
            "Recover the original greys in a DICOM image",
            "Each grey level L from the HRF sample was stored as 255 − L. Pick the polarity and offset that bring the mean absolute error down to zero.",
            "The workshop reader adds the offset first. With MONOCHROME1 it then reverses the sign. Follow a pixel that started at 38.",
            "Choose MONOCHROME1 and −255. The stored value is 217. Adding the offset gives −38 and changing the sign restores 38. The decoded image recovers the full original range of 38 to 129."
        ],
        "geometry": [
            "Does the mask fit if the dimensions match?",
            "Both the mouse kidney image and its mask have 160 × 160 × 3 voxels. Adjust the x spacing and origin until the workshop can count the foreground voxels.",
            "The first voxel centre is at 0 µm and the last at 197.16 µm. How many gaps separate 160 centres?",
            "Set the origin to 0 µm and the spacing to 1.24 µm. The 159 gaps span 197.16 µm. The grids agree and the mask contains 8,695 foreground voxels across the three slices."
        ],
        "occlusion": [
            "Which patch makes Chelsea’s photo brighter when covered?",
            "Cover one of the nine patches in the cat photo. Try black and then the mean of each channel. Find the largest increase in mean image brightness.",
            "The drop is the original score minus the masked score. Look for the most negative value. Number the patches from left to right, one row at a time.",
            "Fill patch 2, in the middle of the top row, with the channel means. The drop is about −0.0062. The fill brightens this dark area. Black gives a positive drop in all nine patches."
        ],
        "inventory": [
            "Two masks have traded places",
            "Compare exports B and C with reference A. Each has the same number of white pixels across two retinal crops. Which export broke the image and mask pairs?",
            "Compare the pair fingerprints. Reversing row order leaves each pair intact.",
            "Choose C. The masks for a and b have traded places. The fingerprint changes even though the total stays at 23,391 white pixels. B only reverses the rows and keeps the fingerprint of A."
        ],
        "subjects": [
            "Eight records, four people and a data leak",
            "Assign the sitting records for participants 3 and 5. Keep four records per group and make sure nobody appears in both training and test data.",
            "Find each person’s walking record. A smartphone can record several activities for the same person.",
            "Put participant 3 in training and 5 in testing. Participants 1 and 3 stay together, as do 5 and 6. Swapping these assignments also gives four rows per group but leaves two people in both groups."
        ],
        "bootstrap": [
            "How many flowers bring the interval below one millimetre?",
            "Take the first 5, 10, 20 and 50 Setosa flowers in Iris. Find the smallest offered sample whose 95% bootstrap interval for mean petal length is narrower than 1 mm.",
            "Subtract the lower endpoint from the upper one. The first few flowers in the file may be more alike than the next few.",
            "Choose 50 flowers. The mean is 14.64 mm and the interval runs from 14.16 to 15.10 mm, a width of 0.94 mm. Going from 5 to 10 flowers actually increases the width from 1.20 to 1.30 mm."
        ],
        "protocol": [
            "Can we compare the highest score?",
            "A rule predicts class 3 if a wine’s flavonoid measurement times a factor falls below a threshold. Across the same 178 wines, find the report that preserves both reference identifiers.",
            "Compare the rule and protocol fingerprints separately. A change to either one breaks the match.",
            "Choose threshold 2 and factor 1. Both fingerprints match and 146 predictions are correct. A factor of 2 gives 166 correct at the same threshold but changes the protocol."
        ],
        "search": [
            "Find the penguin without typing its name",
            "The index describes six animals from Zoo. Put the penguin first with a cosine similarity above 0.90. Names are excluded from the search.",
            "Start with feathers and aquatic. Which trait distinguishes the penguin from the duck in these records?",
            "Choose feathers, aquatic, predator. The penguin ranks first with 0.965. The first two terms alone also put it first, but the score is only 0.839."
        ]
    },
    "nl": {
        "polarity": [
            "Herstel de oorspronkelijke grijstinten in een DICOM-beeld",
            "Elke grijswaarde L uit het HRF-beeld is opgeslagen als 255 − L. Kies de polariteit en de offset die de gemiddelde absolute fout tot nul herleiden.",
            "De lezer telt eerst de offset op. Bij MONOCHROME1 keert hij daarna het teken om. Volg een pixel die oorspronkelijk de waarde 38 had.",
            "Kies MONOCHROME1 en −255. De opgeslagen waarde is 217. Na optelling van de offset krijgt u −38. De tekenomkering levert weer 38 op. Het beeld heeft opnieuw de oorspronkelijke grijswaarden van 38 tot 129."
        ],
        "geometry": [
            "Past het masker als de afmetingen kloppen?",
            "Het beeld van een muizennier en het masker tellen allebei 160 × 160 × 3 voxels. Stel de afstand en de oorsprong langs de x-as zo in dat het atelier de voorgrondvoxels kan tellen.",
            "Het eerste voxelcentrum ligt op 0 µm en het laatste op 197,16 µm. Hoeveel tussenruimten zijn er bij 160 centra?",
            "Kies 0 µm als oorsprong en 1,24 µm als afstand. De 159 tussenruimten beslaan 197,16 µm. De rasters vallen samen en het masker telt over de drie doorsneden 8.695 voorgrondvoxels."
        ],
        "occlusion": [
            "Welk vak maakt de foto van Chelsea lichter als u het afdekt?",
            "Dek een van de negen vakken op de kattenfoto af. Probeer eerst zwart en daarna het gemiddelde van elk kleurkanaal. Zoek de grootste stijging van de gemiddelde helderheid.",
            "Het verschil is de oorspronkelijke score min de score na afdekking. Zoek de meest negatieve waarde. Nummer de vakken per rij van links naar rechts.",
            "Vul vak 2, midden op de bovenste rij, met de kanaalgemiddelden. Het verschil is ongeveer −0,0062. Zo wordt dit donkere deel lichter. Bij een zwarte vulling zijn alle negen verschillen positief."
        ],
        "inventory": [
            "Twee maskers zijn verwisseld",
            "Vergelijk uitvoer B en C met referentie A. De twee netvliesuitsneden hebben samen telkens evenveel witte maskerpixels. Bij welke uitvoer zijn de maskers aan de verkeerde beelden gekoppeld?",
            "Vergelijk de vingerafdrukken van de paren. Bij omkering van de rijvolgorde blijft elk paar intact.",
            "Kies C. De maskers van a en b zijn verwisseld. De vingerafdruk verandert, terwijl het totaal 23.391 witte pixels blijft. B keert alleen de rijvolgorde om en behoudt de vingerafdruk van A."
        ],
        "subjects": [
            "Wie zit er in beide groepen?",
            "Verdeel de zitmetingen van deelnemers 3 en 5. Houd vier waarnemingen per groep en zorg dat niemand in zowel de trainingsset als de testset voorkomt.",
            "Zoek voor elke deelnemer de meting tijdens het lopen. Een smartphone kan meerdere activiteiten van dezelfde persoon vastleggen.",
            "Plaats deelnemer 3 in de trainingsset en 5 in de testset. Deelnemers 1 en 3 blijven bij elkaar, net als 5 en 6. Omgekeerd krijgt u ook vier rijen per groep, maar dan komen twee personen in beide groepen voor."
        ],
        "bootstrap": [
            "Hoeveel bloemen brengen de intervalbreedte onder één millimeter?",
            "Neem de eerste 5, 10, 20 en 50 Setosa-bloemen uit Iris. Kies de kleinste aangeboden steekproef waarvoor het 95%-bootstrapinterval voor de gemiddelde lengte van het kroonblad smaller is dan 1 mm.",
            "Trek de ondergrens af van de bovengrens. De eerste bloemen in het bestand kunnen meer op elkaar lijken dan de volgende.",
            "Kies 50 bloemen. Het gemiddelde is 14,64 mm. Het interval loopt van 14,16 tot 15,10 mm en is dus 0,94 mm breed. Van 5 naar 10 bloemen neemt de breedte juist toe van 1,20 naar 1,30 mm."
        ],
        "protocol": [
            "Is de hoogste score vergelijkbaar?",
            "Een regel voorspelt klasse 3 als de flavonoïdenwaarde van een wijn maal een factor onder een drempel ligt. Zoek voor dezelfde 178 wijnen het rapport dat beide referentiecodes behoudt.",
            "Vergelijk de vingerafdrukken van de regel en het protocol afzonderlijk. Eén wijziging volstaat om de overeenkomst te verbreken.",
            "Kies drempel 2 en factor 1. Beide vingerafdrukken komen overeen en 146 voorspellingen zijn juist. Met factor 2 zijn er bij dezelfde drempel 166 juiste voorspellingen, maar het protocol verandert."
        ],
        "search": [
            "Vind de pinguïn zonder zijn naam te typen",
            "De index beschrijft zes dieren uit Zoo. Zet de pinguïn bovenaan met een cosinusgelijkenis van meer dan 0,90. De zoekopdracht gebruikt geen dierennamen.",
            "Probeer eerst veren en waterdier. Welk kenmerk onderscheidt de pinguïn van de eend in deze gegevens?",
            "Kies veren, waterdier, roofdier. De pinguïn komt bovenaan met 0,965. Met de eerste twee termen staat hij ook bovenaan, maar met slechts 0,839."
        ]
    },
    "de": {
        "polarity": [
            "Die ursprünglichen Grauwerte eines DICOM-Bildes wiederherstellen",
            "Jeder Grauwert L aus der HRF-Aufnahme ist als 255 − L gespeichert. Wählen Sie die Polarität und den Offset so, dass der mittlere absolute Fehler null beträgt.",
            "Die Software addiert zuerst den Offset. Bei MONOCHROME1 kehrt sie anschließend das Vorzeichen um. Verfolgen Sie einen Pixel mit dem ursprünglichen Wert 38.",
            "Wählen Sie MONOCHROME1 und −255. Gespeichert ist 217. Nach Addition des Offsets erhalten Sie −38, nach dem Vorzeichenwechsel wieder 38. Das Bild hat erneut den ursprünglichen Wertebereich von 38 bis 129."
        ],
        "geometry": [
            "Passt die Maske, wenn die Abmessungen stimmen?",
            "Die Aufnahme einer Mäuseniere und die Maske umfassen jeweils 160 × 160 × 3 Voxel. Stellen Sie Abstand und Ursprung auf der x-Achse so ein, dass die Software die Vordergrundvoxel zählen kann.",
            "Das erste Voxelzentrum liegt bei 0 µm, das letzte bei 197,16 µm. Wie viele Abstände liegen zwischen 160 Zentren?",
            "Wählen Sie den Ursprung 0 µm und den Abstand 1,24 µm. Die 159 Abstände ergeben 197,16 µm. Die Raster stimmen überein und die Maske enthält in den drei Schnitten insgesamt 8.695 Vordergrundvoxel."
        ],
        "occlusion": [
            "Welches Feld macht Chelseas Foto beim Abdecken heller?",
            "Decken Sie eines der neun Felder auf dem Katzenfoto ab. Probieren Sie Schwarz und dann die Mittelwerte der einzelnen Farbkanäle aus. Finden Sie den größten Anstieg der mittleren Bildhelligkeit.",
            "Die Differenz ergibt sich aus dem Ausgangswert abzüglich des Werts nach dem Abdecken. Suchen Sie den stärksten negativen Ausschlag. Zählen Sie zeilenweise von links nach rechts.",
            "Füllen Sie Feld 2 oben in der Mitte mit den Kanalmittelwerten. Die Differenz beträgt etwa −0,0062. Die Füllung hellt diesen dunklen Bereich auf. Bei schwarzer Füllung sind alle neun Differenzen positiv."
        ],
        "inventory": [
            "Zwei Masken haben den Platz getauscht",
            "Vergleichen Sie die Exporte B und C mit der Referenz A. Die Masken der beiden Netzhautausschnitte enthalten zusammen jeweils gleich viele weiße Pixel. In welchem Export stimmen die Zuordnungen nicht mehr?",
            "Vergleichen Sie die Prüfsummen der Bild-Masken-Paare. Eine Umkehr der Zeilenreihenfolge lässt die Paare intakt.",
            "Wählen Sie C. Die Masken von a und b wurden vertauscht. Die Prüfsumme ändert sich, obwohl die Summe bei 23.391 weißen Pixeln bleibt. B kehrt nur die Reihenfolge um und behält die Prüfsumme von A."
        ],
        "subjects": [
            "Wessen Daten stehen in beiden Gruppen?",
            "Ordnen Sie die Messungen im Sitzen für Personen 3 und 5 zu. Jede Gruppe soll vier Beobachtungen enthalten. Niemand darf zugleich in Trainings- und Testdaten vorkommen.",
            "Suchen Sie für jede Person die Aufzeichnung beim Gehen. Ein Smartphone kann mehrere Aktivitäten derselben Person erfassen.",
            "Ordnen Sie Person 3 dem Training und Person 5 dem Test zu. Personen 1 und 3 bleiben zusammen, ebenso 5 und 6. Umgekehrt erhalten Sie ebenfalls vier Zeilen pro Gruppe, aber zwei Personen kommen in beiden Gruppen vor."
        ],
        "bootstrap": [
            "Wie viele Blüten bringen die Intervallbreite unter einen Millimeter?",
            "Nehmen Sie die ersten 5, 10, 20 und 50 Setosa-Blüten aus Iris. Bei welcher kleinsten angebotenen Stichprobe ist das 95%-Bootstrap-Intervall für die mittlere Kronblattlänge schmaler als 1 mm?",
            "Ziehen Sie die Untergrenze von der Obergrenze ab. Die ersten Blüten der Datei können einander stärker ähneln als die folgenden.",
            "Wählen Sie 50 Blüten. Der Mittelwert beträgt 14,64 mm. Das Intervall reicht von 14,16 bis 15,10 mm und ist damit 0,94 mm breit. Beim Wechsel von 5 auf 10 Blüten steigt die Breite dagegen von 1,20 auf 1,30 mm."
        ],
        "protocol": [
            "Ist das beste Ergebnis vergleichbar?",
            "Eine Regel sagt Klasse 3 voraus, wenn der mit einem Faktor multiplizierte Flavonoidwert eines Weins unter einem Schwellenwert liegt. Welcher Bericht für dieselben 178 Weine behält beide Referenzkennungen bei?",
            "Vergleichen Sie die Prüfsummen von Regel und Protokoll getrennt. Schon eine Änderung hebt die Übereinstimmung auf.",
            "Wählen Sie Schwellenwert 2 und Faktor 1. Beide Prüfsummen stimmen überein und 146 Vorhersagen sind richtig. Faktor 2 liefert bei derselben Schwelle 166 Treffer, verändert aber das Protokoll."
        ],
        "search": [
            "Den Pinguin ohne seinen Namen finden",
            "Der Index beschreibt sechs Tiere aus Zoo. Bringen Sie den Pinguin mit einer Kosinusähnlichkeit über 0,90 auf Platz eins. Tiernamen sind von der Suche ausgeschlossen.",
            "Probieren Sie zuerst Federn und Wassertier aus. Welches Merkmal unterscheidet den Pinguin in diesen Daten von der Ente?",
            "Wählen Sie Federn, Wassertier, Raubtier. Der Pinguin steht mit 0,965 an erster Stelle. Auch mit den ersten beiden Begriffen liegt er vorn, erreicht aber nur 0,839."
        ]
    }
};
