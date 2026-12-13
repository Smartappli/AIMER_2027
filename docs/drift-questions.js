window.DRIFT_QUESTIONS = {
  "en": {
    "swap": {
      "question": "The site’s Dice score is steady. Which camera lost a full point?",
      "answers": ["Camera A", "Camera B", "Both cameras"],
      "correct": 0,
      "explanation": "A drops from 1 to 0 while B climbs from 0 to 1. The two changes cancel out, so the site still scores 0.5."
    },
    "contrast": {
      "question": "The image looks washed out. Which measure fell to a fifth of its original value?",
      "answers": ["Mean intensity", "Dice score", "Contrast"],
      "correct": 2,
      "explanation": "Contrast falls from 50 to 10. The light and dark pixels are closer in brightness, even though their mean stays at 60."
    },
    "false-alarm": {
      "question": "Dice is still 1. Which case has a prediction error this time?",
      "answers": ["The positive case", "The negative case", "Neither case"],
      "correct": 1,
      "explanation": "The only negative case triggers a false alarm, taking the rate from 0 to 1. Only the positive case counts towards Dice here."
    },
    "replacement": {
      "question": "You want to follow one camera over time. What can you tell from the table alone?",
      "answers": [
        "The team renamed the camera.",
        "The team replaced the camera.",
        "Each period has a different device ID."
      ],
      "correct": 2,
      "explanation": "Only “old” appears in the reference period and only “new” in the current one. Check the equipment list to find out whether the camera itself changed."
    },
    "missing": {
      "question": "What should you put on a chart for the current false alarm rate?",
      "answers": ["No data", "0%", "100%"],
      "correct": 0,
      "explanation": "The reference period had one negative case and zero false alarms. There are no negative cases this time, so there’s no rate to calculate."
    },
    "weights": {
      "question": "Can a weighted average of the intensities shown for A and B give the site’s mean of 50?",
      "answers": ["Yes, if both count equally.", "Yes, if A counts twice.", "No, the site mean is higher than both."],
      "correct": 2,
      "explanation": "The site averages by person. One person’s images at 10 and 30 average 20. The other person has one image at 80. That gives (20 + 80) / 2 = 50, above both device means of 45 and 30."
    },
    "disjoint": {
      "question": "The predicted mask is now the same size as the target. How much of the target does it cover?",
      "answers": ["Part of it", "None of it", "All of it"],
      "correct": 1,
      "explanation": "Dice drops from 2/3 to 0. The only positive case has no overlap. The mask covers half the image, but it’s the wrong half."
    },
    "stable": {
      "question": "All five measures are steady. What could still have changed?",
      "answers": ["The position of the bright region", "The mean intensity", "The false alarm rate"],
      "correct": 0,
      "explanation": "The bright region and its mask moved together. Mean intensity stays at 60, contrast at 20 and Dice at 1. None of these values tells you where the region is."
    }
  },
  "fr": {
    "swap": {
      "question": "Le Dice du site reste stable. Quelle caméra a perdu un point entier ?",
      "answers": ["La caméra A", "La caméra B", "Les deux caméras"],
      "correct": 0,
      "explanation": "Le Dice passe de 1 à 0 sur A et de 0 à 1 sur B. Les deux variations se compensent et le site reste à 0,5."
    },
    "contrast": {
      "question": "L’image paraît délavée. Quelle mesure a été divisée par cinq ?",
      "answers": ["L’intensité moyenne", "Le Dice", "Le contraste"],
      "correct": 2,
      "explanation": "Le contraste passe de 50 à 10. L’écart entre les pixels clairs et les pixels sombres se réduit, même si l’intensité moyenne reste à 60."
    },
    "false-alarm": {
      "question": "Le Dice vaut toujours 1. Sur quel cas la prédiction est-elle erronée cette fois-ci ?",
      "answers": ["Le cas positif", "Le cas négatif", "Aucun des deux"],
      "correct": 1,
      "explanation": "L’unique cas négatif déclenche une fausse alerte. Le taux passe donc de 0 à 1. Ici, seul le cas positif entre dans le calcul du Dice."
    },
    "replacement": {
      "question": "Vous voulez suivre une caméra dans le temps. Que permet d’affirmer le tableau à lui seul ?",
      "answers": [
        "L’équipe a renommé la caméra.",
        "L’équipe a remplacé la caméra.",
        "L’identifiant de l’appareil diffère d’une période à l’autre."
      ],
      "correct": 2,
      "explanation": "Seul « old » figure dans la période de référence et seul « new » dans la période actuelle. Consultez l’inventaire pour savoir si la caméra elle-même a changé."
    },
    "missing": {
      "question": "Sur un graphique, que faut-il indiquer pour le taux actuel de fausses alertes ?",
      "answers": ["Donnée indisponible", "0 %", "100 %"],
      "correct": 0,
      "explanation": "La période de référence comptait un cas négatif et aucune fausse alerte. Cette fois, il n’y a aucun cas négatif. Le taux est donc impossible à calculer."
    },
    "weights": {
      "question": "Peut-on obtenir l’intensité moyenne du site, 50, en pondérant les valeurs de A et B ?",
      "answers": ["Oui, à poids égal.", "Oui, si A compte double.", "Non, la moyenne du site dépasse les deux autres."],
      "correct": 2,
      "explanation": "Le site donne le même poids à chaque personne. L’une a deux images à 10 et 30, soit 20 en moyenne. L’autre a une image à 80. On obtient (20 + 80) / 2 = 50, au-dessus des moyennes de 45 et 30 des deux appareils."
    },
    "disjoint": {
      "question": "Le masque prédit a maintenant la même surface que la cible. Quelle part de la cible recouvre-t-il ?",
      "answers": ["Une partie", "Aucune", "La totalité"],
      "correct": 1,
      "explanation": "Le Dice passe de 2/3 à 0. Il n’y a aucun chevauchement sur le seul cas positif. Le masque couvre la moitié de l’image, mais du mauvais côté."
    },
    "stable": {
      "question": "Les cinq mesures restent stables. Qu’est-ce qui a tout de même pu changer ?",
      "answers": ["La position de la zone claire", "L’intensité moyenne", "Le taux de fausses alertes"],
      "correct": 0,
      "explanation": "La zone claire et son masque se sont décalés ensemble. L’intensité moyenne reste à 60, le contraste à 20 et le Dice à 1. Aucune de ces valeurs ne situe la zone dans l’image."
    }
  },
  "de": {
    "swap": {
      "question": "Der Dice-Wert des Standorts bleibt stabil. Welche Kamera hat einen ganzen Punkt verloren?",
      "answers": ["Kamera A", "Kamera B", "Beide Kameras"],
      "correct": 0,
      "explanation": "Bei A fällt der Dice-Wert von 1 auf 0, bei B steigt er von 0 auf 1. Die Änderungen gleichen sich aus. Der Standort bleibt bei 0,5."
    },
    "contrast": {
      "question": "Das Bild wirkt blass. Welcher Wert ist auf ein Fünftel gesunken?",
      "answers": ["Die mittlere Intensität", "Der Dice-Wert", "Der Kontrast"],
      "correct": 2,
      "explanation": "Der Kontrast sinkt von 50 auf 10. Der Helligkeitsunterschied zwischen hellen und dunklen Pixeln wird kleiner, obwohl die mittlere Intensität bei 60 bleibt."
    },
    "false-alarm": {
      "question": "Der Dice-Wert liegt weiterhin bei 1. In welchem Fall ist die Vorhersage diesmal falsch?",
      "answers": ["Im positiven Fall", "Im negativen Fall", "In keinem der beiden Fälle"],
      "correct": 1,
      "explanation": "Der einzige negative Fall löst einen Fehlalarm aus. Die Fehlalarmrate steigt damit von 0 auf 1. Für den Dice-Wert zählt hier nur der positive Fall."
    },
    "replacement": {
      "question": "Sie möchten eine Kamera über längere Zeit beobachten. Was lässt sich allein aus der Tabelle ablesen?",
      "answers": [
        "Das Team hat die Kamera umbenannt.",
        "Das Team hat die Kamera ersetzt.",
        "Die Gerätekennung unterscheidet sich zwischen den Zeiträumen."
      ],
      "correct": 2,
      "explanation": "Im Referenzzeitraum steht nur „old“, im aktuellen Zeitraum nur „new“. Prüfen Sie im Geräteverzeichnis, ob auch die Kamera selbst gewechselt hat."
    },
    "missing": {
      "question": "Was tragen Sie in einem Diagramm für die aktuelle Fehlalarmrate ein?",
      "answers": ["Keine Daten", "0 %", "100 %"],
      "correct": 0,
      "explanation": "Im Referenzzeitraum gab es einen negativen Fall und keinen Fehlalarm. Diesmal gibt es keinen negativen Fall. Daher lässt sich keine Rate berechnen."
    },
    "weights": {
      "question": "Kann das gewichtete Mittel der Intensitäten von A und B den Standortwert 50 ergeben?",
      "answers": ["Ja, bei gleichem Gewicht.", "Ja, wenn A doppelt zählt.", "Nein, der Standortwert liegt über beiden Gerätewerten."],
      "correct": 2,
      "explanation": "Am Standort zählt jede Person gleich viel. Bei der ersten Person ergeben 10 und 30 im Mittel 20. Die zweite hat ein Bild mit dem Wert 80. Das ergibt (20 + 80) / 2 = 50 und liegt über beiden Gerätewerten 45 und 30."
    },
    "disjoint": {
      "question": "Die vorhergesagte Maske ist jetzt genauso groß wie die Zielfläche. Wie viel davon deckt sie ab?",
      "answers": ["Einen Teil", "Gar nichts", "Die gesamte Fläche"],
      "correct": 1,
      "explanation": "Der Dice-Wert fällt von 2/3 auf 0. Beim einzigen positiven Fall gibt es keine Überlappung. Die Maske bedeckt die falsche Bildhälfte."
    },
    "stable": {
      "question": "Alle fünf Werte bleiben gleich. Was könnte sich trotzdem geändert haben?",
      "answers": ["Die Position des hellen Bereichs", "Die mittlere Intensität", "Die Fehlalarmrate"],
      "correct": 0,
      "explanation": "Der helle Bereich und seine Maske haben sich gemeinsam verschoben. Die mittlere Intensität bleibt bei 60, der Kontrast bei 20 und der Dice-Wert bei 1. Keiner dieser Werte zeigt, wo der Bereich liegt."
    }
  },
  "nl": {
    "swap": {
      "question": "De Dice-score van de locatie blijft gelijk. Welke camera verloor een heel punt?",
      "answers": ["Camera A", "Camera B", "Beide camera’s"],
      "correct": 0,
      "explanation": "Bij A daalt de Dice-score van 1 naar 0, bij B stijgt hij van 0 naar 1. De veranderingen heffen elkaar op. De locatie blijft op 0,5 staan."
    },
    "contrast": {
      "question": "Het beeld oogt flets. Welke waarde is gedaald tot een vijfde van de oorspronkelijke waarde?",
      "answers": ["De gemiddelde intensiteit", "De Dice-score", "Het contrast"],
      "correct": 2,
      "explanation": "Het contrast daalt van 50 naar 10. Het verschil in helderheid tussen lichte en donkere pixels wordt kleiner, terwijl de gemiddelde intensiteit 60 blijft."
    },
    "false-alarm": {
      "question": "De Dice-score is nog steeds 1. In welk geval is de voorspelling deze keer fout?",
      "answers": ["In het positieve geval", "In het negatieve geval", "In geen van beide gevallen"],
      "correct": 1,
      "explanation": "Het enige negatieve geval levert een vals alarm op. Het aandeel valse meldingen stijgt van 0 naar 1. Voor de Dice-score telt hier alleen het positieve geval mee."
    },
    "replacement": {
      "question": "U wilt één camera door de tijd heen volgen. Wat kunt u uit de tabel alleen afleiden?",
      "answers": [
        "Het team gaf de camera een andere naam.",
        "Het team verving de camera.",
        "De apparaatcode verschilt per periode."
      ],
      "correct": 2,
      "explanation": "In de referentieperiode ziet u alleen ‘old’, in de huidige periode alleen ‘new’. Kijk in de inventarislijst of ook de camera zelf is vervangen."
    },
    "missing": {
      "question": "Wat zet u in een grafiek bij het huidige percentage valse meldingen?",
      "answers": ["Geen gegevens", "0%", "100%"],
      "correct": 0,
      "explanation": "In de referentieperiode was er één negatief geval en geen vals alarm. Deze keer zijn er geen negatieve gevallen. U kunt dus geen percentage berekenen."
    },
    "weights": {
      "question": "Kan een gewogen gemiddelde van de intensiteiten bij A en B uitkomen op 50?",
      "answers": ["Ja, als beide even zwaar meetellen.", "Ja, als A dubbel telt.", "Nee, 50 ligt boven beide waarden."],
      "correct": 2,
      "explanation": "Voor de locatie telt elke persoon even zwaar mee. De eerste heeft beelden met intensiteiten 10 en 30, gemiddeld 20. De tweede heeft één beeld met intensiteit 80. Dat geeft (20 + 80) / 2 = 50, hoger dan zowel 45 als 30."
    },
    "disjoint": {
      "question": "Het voorspelde masker is nu even groot als het doelgebied. Hoeveel van dat gebied bedekt het?",
      "answers": ["Een deel", "Helemaal niets", "Het hele gebied"],
      "correct": 1,
      "explanation": "De Dice-score daalt van 2/3 naar 0. Bij het enige positieve geval is er geen overlap. Het masker bedekt de verkeerde helft van het beeld."
    },
    "stable": {
      "question": "Alle vijf waarden blijven gelijk. Wat kan er toch veranderd zijn?",
      "answers": ["De plaats van het lichte gebied", "De gemiddelde intensiteit", "Het percentage valse meldingen"],
      "correct": 0,
      "explanation": "Het lichte gebied en het masker zijn samen verschoven. De gemiddelde intensiteit blijft 60, het contrast 20 en de Dice-score 1. Geen van deze waarden geeft aan waar het gebied ligt."
    }
  }
};
