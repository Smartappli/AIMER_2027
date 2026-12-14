// Generated from audit-labs.md by tools/lab_guides.py
window.AUDIT_TEXT = {
    "fr": {
        "stitch": [
            "Trois pièces, quatre détections",
            "Le détecteur simulé voit deux fois la pièce du milieu de cette photo de Pompéi. Choisissez le seuil d’IoU le plus élevé parmi ceux proposés qui permette de ne compter chaque pièce qu’une fois.",
            "Les deux cadres centraux ont la même hauteur. Leur intersection mesure 38 pixels de large et leur union 56. À partir du seuil choisi, l’atelier conserve la détection la plus sûre.",
            "Choisissez 0,6. Le rapport 38/56 vaut environ 0,679. Les deux cadres centraux issus de tuiles différentes fusionnent à 0,4 et à 0,6. À 0,8, les quatre cadres restent en place."
        ],
        "crop": [
            "Retrouver l’aigle après un recadrage",
            "Le cadre de l’aigle va de (110, 81) à (197, 302). La découpe de 160 × 250 pixels commence en (80, 60). Quelles valeurs faut-il soustraire pour garder le cadre au même endroit sur l’oiseau ?",
            "Le coin supérieur gauche de la découpe devient (0, 0). Appliquez la même translation aux deux coins du cadre.",
            "Soustrayez 80 en x et 60 en y. Le cadre va maintenant de (30, 21) à (117, 242). En soustrayant 60 sur les deux axes, le cadre tient aussi dans l’image, mais il se trouve 20 pixels trop à droite."
        ],
        "paired": [
            "Un meilleur Dice peut-il faire disparaître un chiffre ?",
            "Sur les six chiffres de Semeion, le Dice moyen initial vaut 0,7809. Choisissez la variante qui améliore cette moyenne tout en conservant au moins un pixel commun avec chacun des six chiffres d’origine.",
            "Comparez les lignes chiffre par chiffre. Une prédiction vide pour un seul chiffre peut passer inaperçue dans la moyenne.",
            "Choisissez B. Le Dice moyen monte à 0,8064 et chaque chiffre reste détecté. A atteint 0,8333, mais efface le zéro. C conserve les six chiffres avec une moyenne inférieure à la valeur initiale."
        ],
        "target": [
            "Que décrit l’étiquette d’une fenêtre Landsat ?",
            "Chaque fenêtre de 3 × 3 pixels possède quatre bandes et une seule étiquette pour son pixel central. Choisissez la tâche compatible avec ces annotations et la bande où le centre de la première fenêtre a la valeur la plus élevée.",
            "Un code de terrain au centre ne renseigne ni le contour ni le nombre d’objets dans la fenêtre. Comparez les valeurs centrales des quatre bandes.",
            "Choisissez la classification et la bande 3. La valeur centrale est 118, contre 92, 112 et 85 pour les autres bandes. Les six fenêtres ont chacune une classe cible."
        ],
        "balance": [
            "Réparer une livraison de graines incomplète",
            "Le jeu Seeds contient 70 graines de chacune des trois classes. Il en reste 70, 50 et 30 après un retrait simulé. Rétablissez le moins de lignes possible de la troisième classe pour ramener le plus grand écart à 8 points de pourcentage ou moins.",
            "Après chaque ajout, recalculez la proportion de chaque classe avec le nouveau total. Comparez-la à un tiers.",
            "Rétablissez 20 lignes. Avec 70, 50 et 50 graines, la première classe représente 70/170 du lot. Son écart à un tiers vaut environ 7,84 points. Avec 10 lignes rétablies, l’écart atteint encore 10,42 points."
        ],
        "fixed": [
            "Garder la précision avant le chiffrement",
            "Divisez les trois niveaux sonores Airfoil de 126,201, 125,201 et 125,951 dB par le même nombre. Trouvez le diviseur qui respecte la plage de −32 à 32 et maintient l’erreur maximale après reconstruction sous 1 µdB.",
            "L’encodeur multiplie par 2²⁰ puis arrondit à l’entier le plus proche. Après décodage, il faut rétablir les unités initiales pour mesurer l’erreur.",
            "Divisez par 4. Le maximum passe à 31,55025 et l’erreur maximale vaut environ 0,2136 µdB. Le diviseur 2 laisse les valeurs hors plage. Avec 8, l’erreur remonte à 3,6011 µdB."
        ],
        "cell": [
            "Le bon chiffre dans la mauvaise colonne",
            "Le 1er janvier 2011 à minuit, Bike Sharing indique 13 locations par des abonnés. Retrouvez la cellule qui justifie cette affirmation. Numérotez les lignes et les colonnes à partir de 1 en incluant les en-têtes.",
            "Le nombre 13 apparaît deux fois. Lisez aussi l’heure à gauche et le type de location en haut de la colonne.",
            "Choisissez la ligne 2 et la colonne 3. À la ligne 5, colonne 4, le même nombre correspond au total des locations à 3 h. Le contrôle rejette cette seconde cellule."
        ],
        "citation": [
            "Justifier un chiffre dans une synthèse",
            "Dans les fiches Auto MPG, retrouvez la consommation exprimée en miles par gallon de la Chevrolet Chevelle Malibu. Choisissez une valeur et un extrait qui identifie uniquement sa fiche et contient le nombre annoncé.",
            "Les fiches Chevrolet et Plymouth ont plusieurs mots et chiffres en commun. Vérifiez ce que la citation prouve lorsqu’elle est lue seule.",
            "Choisissez C et 18 mpg. L’extrait A apparaît aussi dans la fiche Plymouth. B nomme le bon véhicule, mais ne contient pas la valeur. C relie le modèle au nombre 18."
        ]
    },
    "en": {
        "stitch": [
            "Three coins, four detections",
            "A simulated detector sees the middle coin twice in this photograph of coins from Pompeii. Find the highest available IoU threshold that still counts each coin once.",
            "The two middle boxes have equal heights. Their intersection is 38 pixels wide and their union spans 56 pixels. At or above the threshold, the workshop keeps the higher scoring detection.",
            "Choose 0.6. The ratio 38/56 is about 0.679. The two middle boxes from separate tiles merge at both 0.4 and 0.6. At 0.8 all four boxes survive."
        ],
        "crop": [
            "Keep the eagle in its box after cropping",
            "The eagle’s box runs from (110, 81) to (197, 302). A 160 × 250 pixel crop begins at (80, 60). What should you subtract to keep the box in the same position on the bird?",
            "The upper left corner of the crop becomes (0, 0). Apply the same translation to both corners of the box.",
            "Subtract 80 from x and 60 from y. The box now runs from (30, 21) to (117, 242). Subtracting 60 on both axes also keeps it inside the crop, but places it 20 pixels too far to the right."
        ],
        "paired": [
            "Can a better Dice score hide a missing digit?",
            "The six Semeion digits have a baseline mean Dice of 0.7809. Choose the variant that improves the mean while retaining at least one pixel of overlap with every original digit.",
            "Compare the strips one digit at a time. An empty prediction for one digit can be easy to miss in a mean.",
            "Choose B. Mean Dice rises to 0.8064 and all six digits retain some overlap. A scores 0.8333 but erases the zero. C keeps all six digits with a mean below baseline."
        ],
        "target": [
            "What does a Landsat patch label describe?",
            "Each 3 × 3 patch has four spectral bands and just one label for its centre pixel. Select the task these annotations support and the band with the largest centre value in the first patch.",
            "A land cover code at the centre tells you neither the outline nor the number of objects in a patch. Compare the four centre values.",
            "Choose classification and band 3. Its centre value is 118, compared with 92, 112 and 85 in the other bands. Each of the six patches has a target class."
        ],
        "balance": [
            "Repair an incomplete seed delivery",
            "Seeds contains 70 grains from each of three classes. A simulated omission leaves 70, 50 and 30. Restore as few rows of the third class as possible to bring the largest gap down to 8 percentage points or less.",
            "After each addition, recalculate the share of each class using the new total. Compare each share with one third.",
            "Restore 20 rows. With 70, 50 and 50 grains, the first class accounts for 70/170 of the batch. Its gap from one third is about 7.84 points. Restoring 10 rows still leaves a gap of 10.42 points."
        ],
        "fixed": [
            "Preserve precision before encryption",
            "Divide the three Airfoil levels of 126.201, 125.201 and 125.951 dB by the same number. Find the divisor that keeps values within −32 to 32 and the maximum reconstruction error below 1 µdB.",
            "The encoder multiplies by 2²⁰ and rounds to the nearest integer. After decoding, restore the original units before measuring the error.",
            "Divide by 4. The maximum drops to 31.55025 and the largest error is about 0.2136 µdB. A divisor of 2 leaves the values out of range. With 8 the error rises to 3.6011 µdB."
        ],
        "cell": [
            "The right number in the wrong column",
            "At midnight on 1 January 2011, Bike Sharing records 13 rentals by registered users. Find the cell that supports this statement. Count rows and columns from 1, including the headers.",
            "The number 13 appears twice. Check the hour on the left and the rider category at the top of the column.",
            "Choose row 2, column 3. In row 5, column 4, the same number is the total number of rentals at 3 a.m. The check rejects that second cell."
        ],
        "citation": [
            "Back up a number in a summary",
            "Find the fuel economy of the Chevrolet Chevelle Malibu in the Auto MPG records. Select a value in miles per gallon and an excerpt that identifies that record alone and contains the stated number.",
            "The Chevrolet and Plymouth records share several words and numbers. Read each proposed quote on its own.",
            "Choose C and 18 mpg. Excerpt A also occurs in the Plymouth record. B names the right car but omits the value. C connects the model to the number 18."
        ]
    },
    "nl": {
        "stitch": [
            "Drie munten, vier detecties",
            "Een gesimuleerde detector ziet de middelste munt op deze foto van munten uit Pompeï twee keer. Kies de hoogste beschikbare IoU-drempel waarbij elke munt maar één keer meetelt.",
            "De twee middelste kaders zijn even hoog. Hun doorsnede is 38 pixels breed en hun vereniging 56 pixels. Vanaf de gekozen drempel behoudt het atelier de detectie met de hoogste score.",
            "Kies 0,6. De verhouding 38/56 is ongeveer 0,679. Bij 0,4 en 0,6 voegt het atelier de twee middelste kaders uit verschillende tegels samen. Bij 0,8 blijven alle vier de kaders staan."
        ],
        "crop": [
            "Houd het kader om de arend na het bijsnijden",
            "Het kader van de arend loopt van (110, 81) tot (197, 302). De uitsnede van 160 × 250 pixels begint bij (80, 60). Welke waarden moet u aftrekken om het kader op dezelfde plek rond de vogel te houden?",
            "De linkerbovenhoek van de uitsnede wordt (0, 0). Verschuif beide hoeken van het kader even ver.",
            "Trek 80 af van x en 60 van y. Het kader loopt nu van (30, 21) tot (117, 242). Als u op beide assen 60 aftrekt, past het kader ook in het beeld, maar staat het 20 pixels te ver naar rechts."
        ],
        "paired": [
            "Kan een hogere Dice-score een verdwenen cijfer verbergen?",
            "De zes Semeion-cijfers hebben aanvankelijk een gemiddelde Dice-score van 0,7809. Kies de variant die het gemiddelde verhoogt en met elk oorspronkelijk cijfer minstens één pixel gemeen heeft.",
            "Vergelijk de stroken cijfer voor cijfer. In het gemiddelde valt een lege voorspelling voor één cijfer nauwelijks op.",
            "Kies B. De gemiddelde Dice-score stijgt tot 0,8064 en alle zes de cijfers behouden enige overlap. A haalt 0,8333 maar wist de nul. C behoudt de zes cijfers met een gemiddelde onder de uitgangswaarde."
        ],
        "target": [
            "Wat beschrijft het label van een Landsat-venster?",
            "Elk venster van 3 × 3 pixels heeft vier spectrale banden en slechts één label voor de middelste pixel. Kies de taak die deze annotaties ondersteunen en de band met de hoogste middenwaarde in het eerste venster.",
            "De bodemklasse in het midden geeft geen informatie over de omtrek of het aantal objecten. Vergelijk de vier waarden van de middelste pixel.",
            "Kies classificatie en band 3. De middelste pixel heeft daar waarde 118, tegenover 92, 112 en 85 in de andere banden. Elk van de zes vensters heeft een doelklasse."
        ],
        "balance": [
            "Vul een onvolledige levering graankorrels aan",
            "Seeds bevat 70 korrels per klasse. Na een gesimuleerde uitval blijven er 70, 50 en 30 over. Herstel zo weinig mogelijk rijen van de derde klasse tot de grootste afwijking hoogstens 8 procentpunten bedraagt.",
            "Bereken na elke toevoeging het aandeel van elke klasse met het nieuwe totaal. Vergelijk elk aandeel met een derde.",
            "Herstel 20 rijen. Bij 70, 50 en 50 korrels is het aandeel van de eerste klasse 70/170. Het verschil met een derde is ongeveer 7,84 punten. Met 10 herstelde rijen bedraagt het nog 10,42 punten."
        ],
        "fixed": [
            "Behoud de nauwkeurigheid vóór versleuteling",
            "Deel de drie Airfoil-niveaus van 126,201, 125,201 en 125,951 dB door hetzelfde getal. Zoek de deler die de waarden binnen −32 tot 32 houdt en de maximale reconstructiefout onder 1 µdB brengt.",
            "De encoder vermenigvuldigt met 2²⁰ en rondt af op het dichtstbijzijnde gehele getal. Reken na het decoderen terug naar de oorspronkelijke eenheid voordat u de fout bepaalt.",
            "Deel door 4. Het maximum daalt tot 31,55025 en de grootste fout bedraagt ongeveer 0,2136 µdB. Bij deling door 2 vallen de waarden buiten het bereik. Bij deling door 8 stijgt de fout tot 3,6011 µdB."
        ],
        "cell": [
            "Het juiste getal in de verkeerde kolom",
            "Op 1 januari 2011 om middernacht vermeldt Bike Sharing 13 verhuringen aan geregistreerde gebruikers. Zoek de cel die deze uitspraak ondersteunt. Tel rijen en kolommen vanaf 1 en tel de koppen mee.",
            "Het getal 13 komt twee keer voor. Controleer het uur links en de gebruikersgroep boven aan de kolom.",
            "Kies rij 2, kolom 3. In rij 5, kolom 4 staat hetzelfde getal voor het totale aantal verhuringen om 3 uur. De controle wijst die tweede cel af."
        ],
        "citation": [
            "Onderbouw een getal in een samenvatting",
            "Hoeveel mijl per gallon haalt de Chevrolet Chevelle Malibu volgens Auto MPG? Kies de waarde en het fragment dat uitsluitend naar die vermelding verwijst en het genoemde getal bevat.",
            "De gegevens van Chevrolet en Plymouth bevatten deels dezelfde woorden en getallen. Lees elk voorgesteld citaat afzonderlijk.",
            "Kies C en 18 mpg. Fragment A komt ook bij de Plymouth voor. B noemt de juiste auto maar mist de waarde. C verbindt het model met het getal 18."
        ]
    },
    "de": {
        "stitch": [
            "Drei Münzen, vier Treffer",
            "Ein simulierter Detektor erfasst die mittlere Münze auf diesem Foto von Münzen aus Pompeji zweimal. Wählen Sie die höchste angebotene IoU-Schwelle, bei der jede Münze nur einmal zählt.",
            "Die beiden mittleren Rahmen sind gleich hoch. Ihre Schnittfläche ist 38 Pixel breit, ihre Vereinigungsfläche 56 Pixel. Ab der gewählten Schwelle bleibt der Treffer mit dem höheren Wert erhalten.",
            "Wählen Sie 0,6. Der Quotient 38/56 beträgt rund 0,679. Bei 0,4 und 0,6 fasst die Software die beiden mittleren Rahmen aus verschiedenen Kacheln zusammen. Bei 0,8 bleiben alle vier Rahmen erhalten."
        ],
        "crop": [
            "Den Rahmen um den Adler beim Zuschneiden erhalten",
            "Der Rahmen um den Adler reicht von (110, 81) bis (197, 302). Der 160 × 250 Pixel große Ausschnitt beginnt bei (80, 60). Welche Werte müssen Sie abziehen, damit der Rahmen am Vogel an derselben Stelle bleibt?",
            "Die linke obere Ecke des Ausschnitts wird zu (0, 0). Verschieben Sie beide Rahmenecken um denselben Betrag.",
            "Ziehen Sie 80 von x und 60 von y ab. Der Rahmen reicht nun von (30, 21) bis (117, 242). Wenn Sie auf beiden Achsen 60 abziehen, liegt er ebenfalls im Bild, aber 20 Pixel zu weit rechts."
        ],
        "paired": [
            "Kann ein besserer Dice-Wert eine fehlende Ziffer verdecken?",
            "Bei den sechs Semeion-Ziffern beträgt der mittlere Dice-Wert anfangs 0,7809. Wählen Sie die Variante, die den Mittelwert erhöht und mit jeder ursprünglichen Ziffer mindestens ein Pixel gemeinsam hat.",
            "Vergleichen Sie die Streifen Ziffer für Ziffer. Im Mittelwert kann eine leere Vorhersage für eine Ziffer leicht untergehen.",
            "Wählen Sie B. Der mittlere Dice-Wert steigt auf 0,8064 und bei allen sechs Ziffern bleibt eine Überlappung erhalten. A erreicht 0,8333, löscht aber die Null. C erhält alle Ziffern, liegt jedoch unter dem Ausgangswert."
        ],
        "target": [
            "Was beschreibt das Label eines Landsat-Ausschnitts?",
            "Jeder Ausschnitt von 3 × 3 Pixeln hat vier Spektralbänder und nur ein Label für das mittlere Pixel. Welche Aufgabe unterstützen diese Annotationen und in welchem Band ist der mittlere Pixelwert im ersten Ausschnitt am höchsten?",
            "Die Bodenklasse im Zentrum verrät weder die Kontur noch die Anzahl der Objekte. Vergleichen Sie die vier Werte im Zentrum.",
            "Wählen Sie Klassifikation und Band 3. Im Zentrum steht 118, in den übrigen Bändern 92, 112 und 85. Für jeden der sechs Ausschnitte ist eine Zielklasse bekannt."
        ],
        "balance": [
            "Eine unvollständige Getreidelieferung ergänzen",
            "Seeds enthält 70 Körner je Klasse. Nach einem simulierten Ausfall verbleiben 70, 50 und 30. Ergänzen Sie möglichst wenige Zeilen der dritten Klasse, bis die größte Abweichung höchstens 8 Prozentpunkte beträgt.",
            "Berechnen Sie nach jeder Ergänzung die Anteile mit der neuen Gesamtzahl. Vergleichen Sie jeden Anteil mit einem Drittel.",
            "Ergänzen Sie 20 Zeilen. Bei 70, 50 und 50 Körnern beträgt der Anteil der ersten Klasse 70/170. Die Abweichung von einem Drittel liegt bei rund 7,84 Punkten. Bei 10 zusätzlichen Zeilen beträgt sie noch 10,42 Punkte."
        ],
        "fixed": [
            "Genauigkeit vor der Verschlüsselung erhalten",
            "Teilen Sie die drei Airfoil-Pegel 126,201, 125,201 und 125,951 dB durch dieselbe Zahl. Finden Sie den Divisor, der die Werte im Bereich von −32 bis 32 und den maximalen Rekonstruktionsfehler unter 1 µdB hält.",
            "Der Kodierer multipliziert mit 2²⁰ und rundet auf die nächste ganze Zahl. Rechnen Sie vor der Fehlermessung wieder in die ursprüngliche Einheit um.",
            "Teilen Sie durch 4. Das Maximum sinkt auf 31,55025 und der größte Fehler beträgt etwa 0,2136 µdB. Bei Division durch 2 liegen die Werte außerhalb des Bereichs. Bei Division durch 8 steigt der Fehler auf 3,6011 µdB."
        ],
        "cell": [
            "Die richtige Zahl in der falschen Spalte",
            "Für den 1. Januar 2011 um Mitternacht verzeichnet Bike Sharing 13 Ausleihen durch registrierte Personen. Finden Sie die zugehörige Zelle. Zählen Sie Zeilen und Spalten einschließlich der Überschriften ab 1.",
            "Die Zahl 13 kommt zweimal vor. Prüfen Sie links die Uhrzeit und oben die Nutzergruppe.",
            "Wählen Sie Zeile 2, Spalte 3. In Zeile 5, Spalte 4 steht dieselbe Zahl für alle Ausleihen um 3 Uhr. Die Prüfung lehnt diese zweite Zelle ab."
        ],
        "citation": [
            "Eine Zahl in einer Zusammenfassung belegen",
            "Wie viele Meilen pro Gallone schafft der Chevrolet Chevelle Malibu laut Auto MPG? Wählen Sie den Wert und einen Auszug, der nur diesen Eintrag bezeichnet und die angegebene Zahl enthält.",
            "Die Einträge für Chevrolet und Plymouth teilen sich mehrere Wörter und Zahlen. Lesen Sie jeden Auszug für sich.",
            "Wählen Sie C und 18 mpg. Auszug A kommt auch beim Plymouth vor. B nennt das richtige Fahrzeug, lässt den Wert aber aus. C verbindet das Modell mit der Zahl 18."
        ]
    }
};
