window.PRACTICAL_TEXT = {
  "en": {
    "swap": [
      "Flag the right camera",
      "Choose what to monitor and set the allowed Dice drop. Trigger a review only for the camera that lost one point.",
      "Compare each camera across periods. A drop exactly at the limit is allowed.",
      "A fell from 1 to 0 while B rose from 0 to 1. The site stayed at 0.5. A limit below 1 catches A’s drop."
    ],
    "contrast": [
      "Restore the contrast",
      "Adjust the intensity of each half of the image to bring the mean back to 60 and the contrast to 50.",
      "The halves have equal area. Try moving their intensities in opposite directions by the same amount.",
      "The levels 10 and 110 are each 50 units from the mean of 60. That distance gives the contrast here."
    ],
    "false-alarm": [
      "Count every nucleus once",
      "Adjust the simulated detector’s confidence threshold and artifact filter. Keep all 12 annotated nuclei in this BBBC039 image with no extra boxes.",
      "Check missed nuclei and extra boxes separately. They can cancel out in the total.",
      "One nucleus scores 0.45 and the artifact scores 0.65. A threshold of 0.4 keeps all 12 nuclei. Excluding the confirmed artifact removes the extra box."
    ],
    "replacement": [
      "Match device IDs to periods",
      "Use the report to assign S/old and S/new to the periods in which they appear. Keep the two IDs separate.",
      "Read the image counts for each ID from the reference period to the current period.",
      "S/old appears only in the reference period and S/new only in the current one. Check the inventory to see whether the camera itself changed."
    ],
    "missing": [
      "Set the false alarm rate",
      "Set the counts of negative cases with and without an alarm. Build a set of four negative cases with a 25% false alarm rate.",
      "Both groups count toward the total. Which group belongs in the numerator?",
      "One false alarm and three cases without alarms give 1 out of 4, or 25%. With no negative cases, the rate is undefined."
    ],
    "weights": [
      "Give each person equal weight",
      "Assign two images to P1 and one to P2. Find the grouping that gives a site mean intensity of 50 when each person counts equally.",
      "Average each person’s intensities first. Then take the midpoint of the two means.",
      "P1’s 10 and 30 average 20. P2’s single image gives 80. The mean is 50 per person and 40 per image."
    ],
    "disjoint": [
      "Shift both masks together",
      "Find the smallest rightward shift in whole pixels that puts Dice below 0.5 for the cracks and above 0.95 for the sky.",
      "Start at zero and move one pixel at a time. Zeros fill the empty columns on the left.",
      "At 2 pixels, Dice is about 0.365 for the thin cracks and 0.996 for the sky. The broad sky region retains almost all its overlap."
    ],
    "stable": [
      "Spot the hidden copy",
      "Compare the four images with the training digit. Select the copy flagged only by the orientation check, then the test digit with no matches.",
      "Compare the strokes from left to right. A change of file format can leave every pixel in place.",
      "Mirroring reverses the columns, so only the orientation check catches the copy. The separate test image is another handwritten 3 and triggers no alerts."
    ]
  },
  "fr": {
    "swap": [
      "Repérez la caméra à vérifier",
      "Choisissez ce que vous surveillez et réglez la baisse de Dice tolérée. Seule la caméra qui perd un point doit déclencher une alerte.",
      "Comparez les deux périodes pour chaque caméra. Une baisse égale à la limite reste acceptable.",
      "A perd un point et B en gagne un. Le Dice du site reste à 0,5. Une limite inférieure à 1 signale la baisse sur A."
    ],
    "contrast": [
      "Rétablissez le contraste",
      "Réglez l’intensité de chaque moitié de l’image pour retrouver une moyenne de 60 et un contraste de 50.",
      "Les deux moitiés ont la même surface. Essayez d’augmenter une intensité et de diminuer l’autre d’autant.",
      "Les intensités 10 et 110 s’écartent chacune de 50 unités de la moyenne de 60. Cet écart donne ici le contraste."
    ],
    "false-alarm": [
      "Comptez chaque noyau une fois",
      "Réglez le seuil de confiance et le filtre du détecteur simulé. Encadrez les 12 noyaux annotés de cette image BBBC039 sans ajouter de cadre superflu.",
      "Vérifiez séparément les noyaux manqués et les cadres en trop. Les deux erreurs peuvent se compenser dans le total.",
      "Un noyau obtient 0,45 et l’artefact 0,65. Le seuil de 0,4 conserve les 12 noyaux. Exclure l’artefact confirmé élimine le cadre en trop."
    ],
    "replacement": [
      "Associez chaque identifiant à sa période",
      "D’après le rapport, indiquez quand apparaissent S/old et S/new. Gardez les deux identifiants séparés.",
      "Pour chaque identifiant, lisez le nombre d’images de la période de référence puis celui de la période actuelle.",
      "S/old apparaît uniquement en période de référence et S/new uniquement en période actuelle. Consultez l’inventaire pour savoir si la caméra elle-même a changé."
    ],
    "missing": [
      "Réglez le taux de fausses alertes",
      "Répartissez quatre cas négatifs entre les deux groupes, avec et sans alerte, pour obtenir 25 % de fausses alertes.",
      "Les deux groupes entrent dans le total. Lequel figure au numérateur ?",
      "Une fausse alerte et trois cas sans alerte donnent 1 sur 4, soit 25 %. Sans cas négatif, le taux est impossible à calculer."
    ],
    "weights": [
      "Donnez le même poids à chacun",
      "Attribuez deux images à P1 et une à P2. Retrouvez une intensité moyenne de 50 pour le site en donnant le même poids aux deux personnes.",
      "Calculez d’abord la moyenne de chaque personne, puis la moyenne de ces deux résultats.",
      "Pour P1, la moyenne de 10 et 30 vaut 20. L’unique image de P2 vaut 80. La moyenne par personne atteint 50, celle par image 40."
    ],
    "disjoint": [
      "Décalez les masques vers la droite",
      "Quel est le plus petit décalage en pixels entiers qui donne un Dice inférieur à 0,5 pour les fissures et supérieur à 0,95 pour le ciel ?",
      "Partez de zéro et avancez pixel par pixel. Les nouvelles colonnes à gauche se remplissent de zéros.",
      "À 2 pixels, le Dice vaut environ 0,365 pour les fissures et 0,996 pour le ciel. Les fines fissures perdent bien plus de recouvrement."
    ],
    "stable": [
      "Repérez la copie cachée",
      "Comparez les quatre images au chiffre d’entraînement. Sélectionnez d’abord la copie signalée uniquement par le contrôle d’orientation, puis le chiffre de test sans aucune correspondance.",
      "Comparez les tracés de gauche à droite. Un changement de format peut laisser chaque pixel à sa place.",
      "L’effet miroir inverse l’ordre des colonnes. Seul le contrôle d’orientation repère la copie. Le 3 du jeu de test ne déclenche aucune alerte."
    ]
  },
  "nl": {
    "swap": [
      "Spoor de juiste camera op",
      "Kies wat u wilt bewaken en stel de toegestane daling van de Dice-score in. Laat alleen de camera die een heel punt verloor een melding geven.",
      "Vergelijk de twee periodes per camera. Een daling die precies op de grens ligt, is toegestaan.",
      "A verliest één punt en B wint er één. De locatiescore blijft 0,5. Een grens onder 1 geeft bij A een melding."
    ],
    "contrast": [
      "Herstel het contrast",
      "Pas de intensiteit van beide beeldhelften aan tot u weer een gemiddelde van 60 en een contrast van 50 hebt.",
      "Beide helften zijn even groot. Verhoog de ene intensiteit en verlaag de andere met dezelfde waarde.",
      "De waarden 10 en 110 liggen allebei 50 eenheden van het gemiddelde van 60. Die afstand bepaalt hier het contrast."
    ],
    "false-alarm": [
      "Tel elke celkern één keer",
      "Stel de drempelwaarde en het artefactfilter van de gesimuleerde detector in. Omkader alle 12 gemarkeerde celkernen in dit BBBC039-beeld zonder extra kaders.",
      "Controleer gemiste celkernen en extra kaders afzonderlijk. In het totaal kunnen die fouten elkaar opheffen.",
      "Eén celkern scoort 0,45 en het artefact 0,65. Bij een drempel van 0,4 blijven alle 12 kernen behouden. Het artefactfilter verwijdert het extra kader."
    ],
    "replacement": [
      "Koppel elke apparaatcode aan een periode",
      "Geef aan in welke periode S/old en S/new in het rapport voorkomen. Houd de twee codes apart.",
      "Bekijk per code het aantal beelden in de referentieperiode en in de huidige periode.",
      "S/old komt alleen voor in de referentieperiode en S/new alleen in de huidige periode. Controleer in de inventarislijst of ook de camera zelf is vervangen."
    ],
    "missing": [
      "Stel het percentage valse meldingen in",
      "Pas de aantallen negatieve gevallen met en zonder alarm aan. Zorg voor vier negatieve gevallen in totaal en 25% valse meldingen.",
      "Beide groepen tellen mee voor het totaal. Welke groep komt in de teller van de breuk?",
      "Eén vals alarm en drie gevallen zonder alarm geven 1 op 4, dus 25%. Zonder negatieve gevallen kunt u geen percentage berekenen."
    ],
    "weights": [
      "Laat iedereen even zwaar meetellen",
      "Wijs twee beelden toe aan P1 en één aan P2. Zoek de verdeling die bij gelijk gewicht per persoon een gemiddelde intensiteit van 50 oplevert.",
      "Bereken eerst het gemiddelde per persoon en neem dan het gemiddelde van die twee uitkomsten.",
      "Voor P1 geven 10 en 30 een gemiddelde van 20. P2 heeft één beeld met intensiteit 80. Per persoon is het gemiddelde 50, per beeld 40."
    ],
    "disjoint": [
      "Verschuif beide maskers tegelijk",
      "Zoek de kleinste verschuiving naar rechts in hele pixels waarbij de Dice-score voor de scheuren onder 0,5 en voor de lucht boven 0,95 ligt.",
      "Begin bij nul en schuif telkens één pixel op. De nieuwe kolommen links worden gevuld met nullen.",
      "Bij 2 pixels is de Dice-score ongeveer 0,365 voor de smalle scheuren en 0,996 voor de lucht. Het grote luchtvlak behoudt bijna alle overlap."
    ],
    "stable": [
      "Vind de verborgen kopie",
      "Vergelijk de vier beelden met het trainingsvoorbeeld. Kies eerst de kopie die alleen de oriëntatiecontrole herkent en dan het cijfer uit de testset zonder overeenkomsten.",
      "Vergelijk de lijnen van links naar rechts. Bij een ander bestandsformaat kan elke pixel op dezelfde plek blijven.",
      "Spiegelen keert de volgorde van de kolommen om. Daardoor herkent alleen de oriëntatiecontrole de kopie. De andere handgeschreven 3 uit de testset geeft geen meldingen."
    ]
  },
  "de": {
    "swap": [
      "Finden Sie die auffällige Kamera",
      "Wählen Sie, was Sie überwachen, und legen Sie den erlaubten Rückgang des Dice-Werts fest. Nur die Kamera mit einem ganzen Punkt Verlust soll eine Prüfung auslösen.",
      "Vergleichen Sie beide Zeiträume für jede Kamera. Ein Rückgang genau bis zum Grenzwert ist zulässig.",
      "A verliert einen Punkt, B gewinnt einen dazu. Der Standort bleibt bei 0,5. Ein Grenzwert unter 1 erfasst den Rückgang bei A."
    ],
    "contrast": [
      "Stellen Sie den Kontrast wieder her",
      "Passen Sie die Intensität beider Bildhälften an, bis der Mittelwert wieder bei 60 und der Kontrast bei 50 liegt.",
      "Beide Hälften sind gleich groß. Erhöhen Sie die eine Intensität und senken Sie die andere um denselben Betrag.",
      "Die Intensitäten 10 und 110 liegen jeweils 50 Einheiten vom Mittelwert 60 entfernt. Dieser Abstand ergibt hier den Kontrast."
    ],
    "false-alarm": [
      "Zählen Sie jeden Zellkern einmal",
      "Stellen Sie die Konfidenzschwelle und den Artefaktfilter des simulierten Detektors ein. Erfassen Sie alle 12 markierten Zellkerne im BBBC039-Bild ohne zusätzliche Rahmen.",
      "Prüfen Sie übersehene Zellkerne und überzählige Rahmen getrennt. In der Gesamtzahl können sich beide Fehler ausgleichen.",
      "Ein Zellkern erhält nur 0,45, das Artefakt dagegen 0,65. Bei einer Schwelle von 0,4 bleiben alle 12 Zellkerne erfasst. Der Ausschluss des bestätigten Artefakts entfernt den überzähligen Rahmen."
    ],
    "replacement": [
      "Ordnen Sie die Gerätekennungen zu",
      "Lesen Sie im Bericht nach, in welchem Zeitraum S/old und S/new jeweils vorkommen. Behandeln Sie die beiden Kennungen getrennt.",
      "Vergleichen Sie für jede Kennung die Bildanzahl im Referenzzeitraum mit der im aktuellen Zeitraum.",
      "S/old erscheint nur im Referenzzeitraum und S/new nur im aktuellen Zeitraum. Prüfen Sie im Geräteverzeichnis, ob auch die Kamera selbst ausgetauscht wurde."
    ],
    "missing": [
      "Stellen Sie die Fehlalarmrate ein",
      "Passen Sie die Anzahl der negativen Fälle mit und ohne Alarm an. Ziel sind insgesamt vier negative Fälle mit einer Fehlalarmrate von 25 %.",
      "Beide Gruppen zählen zur Gesamtzahl. Welche Gruppe gehört in den Zähler des Bruchs?",
      "Ein Fehlalarm und drei Fälle ohne Alarm ergeben 1 von 4, also 25 %. Ohne negative Fälle lässt sich die Rate nicht berechnen."
    ],
    "weights": [
      "Gewichten Sie beide Personen gleich",
      "Ordnen Sie P1 zwei Bilder und P2 ein Bild zu. Finden Sie die Verteilung, die bei gleichem Gewicht pro Person eine mittlere Intensität von 50 ergibt.",
      "Berechnen Sie zuerst den Mittelwert für jede Person. Bilden Sie dann den Mittelwert der beiden Ergebnisse.",
      "Für P1 ergeben 10 und 30 im Mittel 20. Das einzige Bild von P2 hat die Intensität 80. Der Mittelwert pro Person beträgt 50, der pro Bild 40."
    ],
    "disjoint": [
      "Verschieben Sie beide Masken gemeinsam",
      "Um wie viele ganze Pixel müssen Sie die Masken mindestens nach rechts verschieben, damit der Dice-Wert für Risse unter 0,5 und für den Himmel über 0,95 liegt?",
      "Beginnen Sie bei null und gehen Sie pixelweise vor. Links füllen Nullen die neuen Spalten.",
      "Bei 2 Pixeln liegt der Dice-Wert für die schmalen Risse bei etwa 0,365 und für den Himmel bei 0,996. Die Himmelsflächen überlappen noch fast vollständig."
    ],
    "stable": [
      "Finden Sie die versteckte Kopie",
      "Vergleichen Sie die vier Bilder mit der Trainingsziffer. Wählen Sie zuerst die Kopie, die nur die Orientierungsprüfung erkennt, dann die Testziffer ohne Treffer.",
      "Vergleichen Sie die Striche von links nach rechts. Bei einem Formatwechsel kann jedes Pixel an seinem Platz bleiben.",
      "Die Spiegelung kehrt die Spaltenfolge um. Daher erkennt nur die Orientierungsprüfung die Kopie. Die andere handgeschriebene 3 aus dem Testdatensatz löst keine Warnung aus."
    ]
  }
};
