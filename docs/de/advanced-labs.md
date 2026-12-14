# Aufgaben 17–24 · Von Bilddateien zu Suchergebnissen

[English](../advanced-labs.md) · [Français](../fr/advanced-labs.md) · [Nederlands](../nl/advanced-labs.md) · **Deutsch**

[Aufgaben 1–8](drift-lab.md) · [Aufgaben 9–16](more-labs.md) · [Aufgaben 25–32](audit-labs.md) · Kann ein besserer Mittelwert eine fehlende Ziffer verdecken?

Wählen Sie eine Aufgabe. Nutzen Sie die Tabelle für eine Vorhersage und klappen Sie danach die Lösung auf. Mit aktiviertem JavaScript können Sie Einstellungen ändern und Ihr Protokoll herunterladen. Offline öffnen Sie `docs/drift-lab.html`.

Die Tabellen beruhen auf öffentlichen Daten. Dateieinstellungen, Masken, Gruppeneinteilung und Vorhersageregel wurden für die Übungen erstellt. Führen Sie den jeweiligen Befehl im Verzeichnis `imaging/` aus, um die Berechnung nachzuvollziehen. Beim ersten Start kann `uv` Abhängigkeiten herunterladen. Die Daten liegen bei.

## 17. Die ursprünglichen Grauwerte eines DICOM-Bildes wiederherstellen

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/polarity)

Jeder Grauwert L aus der HRF-Aufnahme ist als 255 − L gespeichert. Wählen Sie die Polarität und den Offset so, dass der mittlere absolute Fehler null beträgt.

> Die Software addiert zuerst den Offset. Bei MONOCHROME1 kehrt sie anschließend das Vorzeichen um. Verfolgen Sie einen Pixel mit dem ursprünglichen Wert 38.

| Polarität | Offset | Grauwerte | Mittlerer absoluter Fehler |
| --- | --- | --- | --- |
| MONOCHROME2 | 0 | 126 … 217 | 56,3231 |
| MONOCHROME2 | -255 | -129 … -38 | 198,6797 |
| MONOCHROME1 | 0 | -217 … -126 | 255 |
| MONOCHROME1 | -255 | 38 … 129 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals polarity
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie MONOCHROME1 und −255. Gespeichert ist 217. Nach Addition des Offsets erhalten Sie −38, nach dem Vorzeichenwechsel wieder 38. Das Bild hat erneut den ursprünglichen Wertebereich von 38 bis 129.

Für diese Aufgabe erzeugen wir eine DICOM-Datei mit dem Skalierungsfaktor 1. Die Vorschau begrenzt die Anzeige auf 0–255. Die Fehlerberechnung berücksichtigt auch negative Werte.

</details>

## 18. Passt die Maske, wenn die Abmessungen stimmen?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/geometry)

Die Aufnahme einer Mäuseniere und die Maske umfassen jeweils 160 × 160 × 3 Voxel. Stellen Sie Abstand und Ursprung auf der x-Achse so ein, dass die Software die Vordergrundvoxel zählen kann.

> Das erste Voxelzentrum liegt bei 0 µm, das letzte bei 197,16 µm. Wie viele Abstände liegen zwischen 160 Zentren?

| Abstand auf der x-Achse (µm) | Ursprung auf der x-Achse (µm) | Letztes Zentrum (µm) |
| --- | --- | --- |
| 1,24 | 0 | 197,16 |
| 1,24 | 24,8 | 221,96 |
| 2,48 | 0 | 394,32 |
| 2,48 | 24,8 | 419,12 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals geometry
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie den Ursprung 0 µm und den Abstand 1,24 µm. Die 159 Abstände ergeben 197,16 µm. Die Raster stimmen überein und die Maske enthält in den drei Schnitten insgesamt 8.695 Vordergrundvoxel.

Verschieben Sie den Ursprung um 24,8 µm. Die Abmessungen bleiben gleich, das letzte Zentrum liegt jetzt aber bei 221,96 µm. Die Zählung entfällt. Die Übungsmaske erfasst Intensitäten ab 128.

</details>

## 19. Welches Feld macht Chelseas Foto beim Abdecken heller?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/occlusion)

Decken Sie eines der neun Felder auf dem Katzenfoto ab. Probieren Sie Schwarz und dann die Mittelwerte der einzelnen Farbkanäle aus. Finden Sie den größten Anstieg der mittleren Bildhelligkeit.

> Die Differenz ergibt sich aus dem Ausgangswert abzüglich des Werts nach dem Abdecken. Suchen Sie den stärksten negativen Ausschlag. Zählen Sie zeilenweise von links nach rechts.

| Feld | Schwarz | Kanalmittelwerte |
| --- | --- | --- |
| 1 | 0,05285 | 0,00262 |
| 2 | 0,04405 | -0,00617 |
| 3 | 0,04787 | -0,00236 |
| 4 | 0,04731 | -0,00292 |
| 5 | 0,0458 | -0,00443 |
| 6 | 0,04971 | -0,00052 |
| 7 | 0,05596 | 0,00573 |
| 8 | 0,0472 | -0,00303 |
| 9 | 0,0613 | 0,01107 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals occlusion
```

<details>
<summary>Musterlösung anzeigen</summary>

Füllen Sie Feld 2 oben in der Mitte mit den Kanalmittelwerten. Die Differenz beträgt etwa −0,0062. Die Füllung hellt diesen dunklen Bereich auf. Bei schwarzer Füllung sind alle neun Differenzen positiv.

Der Messwert ist das Mittel der auf 0 bis 1 skalierten RGB-Komponenten. Wir prüfen, wie empfindlich er auf die Füllfarbe reagiert. Ein Klassifikationsmodell kommt dabei nicht zum Einsatz.

</details>

## 20. Zwei Masken haben den Platz getauscht

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/inventory)

Vergleichen Sie die Exporte B und C mit der Referenz A. Die Masken der beiden Netzhautausschnitte enthalten zusammen jeweils gleich viele weiße Pixel. In welchem Export stimmen die Zuordnungen nicht mehr?

> Vergleichen Sie die Prüfsummen der Bild-Masken-Paare. Eine Umkehr der Zeilenreihenfolge lässt die Paare intakt.

| Export | Weiße Pixel | Prüfsumme der Paare |
| --- | --- | --- |
| A | 23391 | a2c9ea15 |
| B | 23391 | a2c9ea15 |
| C | 23391 | a8a4a7f4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals inventory
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie C. Die Masken von a und b wurden vertauscht. Die Prüfsumme ändert sich, obwohl die Summe bei 23.391 weißen Pixeln bleibt. B kehrt nur die Reihenfolge um und behält die Prüfsumme von A.

Die Masken markieren Pixel mit einem Grünwert über 84 und haben keine anatomische Bedeutung. Auch eine neue Dateikodierung kann die Prüfsumme ändern. Prüfen Sie deshalb die einzelnen Paare.

</details>

## 21. Wessen Daten stehen in beiden Gruppen?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/subjects)

Ordnen Sie die Messungen im Sitzen für Personen 3 und 5 zu. Jede Gruppe soll vier Beobachtungen enthalten. Niemand darf zugleich in Trainings- und Testdaten vorkommen.

> Suchen Sie für jede Person die Aufzeichnung beim Gehen. Ein Smartphone kann mehrere Aktivitäten derselben Person erfassen.

| Person | Aktivität | Gruppe |
| --- | --- | --- |
| 1 | Gehen | Training |
| 1 | Sitzen | Training |
| 3 | Gehen | Training |
| 3 | Sitzen | ? |
| 5 | Gehen | Test |
| 5 | Sitzen | ? |
| 6 | Gehen | Test |
| 6 | Sitzen | Test |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals subjects
```

<details>
<summary>Musterlösung anzeigen</summary>

Ordnen Sie Person 3 dem Training und Person 5 dem Test zu. Personen 1 und 3 bleiben zusammen, ebenso 5 und 6. Umgekehrt erhalten Sie ebenfalls vier Zeilen pro Gruppe, aber zwei Personen kommen in beiden Gruppen vor.

Die Übung verwendet acht Kombinationen aus Person und Aktivität aus den Trainingsdaten von UCI HAR. Sie erlaubt keine Aussage über die veröffentlichte Aufteilung.

</details>

## 22. Wie viele Blüten bringen die Intervallbreite unter einen Millimeter?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/bootstrap)

Nehmen Sie die ersten 5, 10, 20 und 50 Setosa-Blüten aus Iris. Bei welcher kleinsten angebotenen Stichprobe ist das 95%-Bootstrap-Intervall für die mittlere Kronblattlänge schmaler als 1 mm?

> Ziehen Sie die Untergrenze von der Obergrenze ab. Die ersten Blüten der Datei können einander stärker ähneln als die folgenden.

| Blüten | Mittlere Länge (mm) | 95%-Intervall (mm) |
| --- | --- | --- |
| 5 | 14 | 13,4 … 14,6 |
| 10 | 14,5 | 13,9 … 15,2 |
| 20 | 14,35 | 13,74875 … 14,95 |
| 50 | 14,64 | 14,16 … 15,1 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals bootstrap
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie 50 Blüten. Der Mittelwert beträgt 14,64 mm. Das Intervall reicht von 14,16 bis 15,10 mm und ist damit 0,94 mm breit. Beim Wechsel von 5 auf 10 Blüten steigt die Breite dagegen von 1,20 auf 1,30 mm.

Für jeden Umfang zieht die Software mit Zurücklegen 2.000 gleich große Stichproben und bestimmt die Quantile 2,5 % und 97,5 % der Mittelwerte. Der Startwert ist 2027. Wir setzen unabhängige Zeilen voraus. Diese Teilmengen liefern keine allgemeine Mindestgröße für Stichproben.

</details>

## 23. Ist das beste Ergebnis vergleichbar?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/protocol)

Eine Regel sagt Klasse 3 voraus, wenn der mit einem Faktor multiplizierte Flavonoidwert eines Weins unter einem Schwellenwert liegt. Welcher Bericht für dieselben 178 Weine behält beide Referenzkennungen bei?

> Vergleichen Sie die Prüfsummen von Regel und Protokoll getrennt. Schon eine Änderung hebt die Übereinstimmung auf.

| Schwelle × Faktor | Regel | Protokoll | Richtige Vorhersagen |
| --- | --- | --- | --- |
| Referenz | 560da471 | 12a143cd | — |
| 1,5 × 1 | cde45a6a | 12a143cd | 165 |
| 1,5 × 2 | cde45a6a | 58c92062 | 156 |
| 2 × 1 | 560da471 | 12a143cd | 146 |
| 2 × 2 | 560da471 | 58c92062 | 166 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals protocol
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie Schwellenwert 2 und Faktor 1. Beide Prüfsummen stimmen überein und 146 Vorhersagen sind richtig. Faktor 2 liefert bei derselben Schwelle 166 Treffer, verändert aber das Protokoll.

Alle vier Versuche verwenden dieselben Zeilen. Eine einfache Regel ersetzt ein trainiertes Modell. Die Software vergleicht die angegebenen SHA-256-Kennungen. Diese belegen den tatsächlichen Rechenweg nicht.

</details>

## 24. Den Pinguin ohne seinen Namen finden

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/search)

Der Index beschreibt sechs Tiere aus Zoo. Bringen Sie den Pinguin mit einer Kosinusähnlichkeit über 0,90 auf Platz eins. Tiernamen sind von der Suche ausgeschlossen.

> Probieren Sie zuerst Federn und Wassertier aus. Welches Merkmal unterscheidet den Pinguin in diesen Daten von der Ente?

| Suchbegriffe | Erster Treffer | Kosinus |
| --- | --- | --- |
| Flossen, Wassertier | Barsch | 0,839 |
| Federn, flugfähig | Huhn | 0,964 |
| Federn, Wassertier | Pinguin | 0,839 |
| Federn, Wassertier, Raubtier | Pinguin | 0,965 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals search
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie Federn, Wassertier, Raubtier. Der Pinguin steht mit 0,965 an erster Stelle. Auch mit den ersten beiden Begriffen liegt er vorn, erreicht aber nur 0,839.

Die übersetzten Merkmale stehen für englische Begriffe in der Datei. Die Software projiziert Suchanfrage und Beschreibungen in denselben Raum und vergleicht ihre Richtungen. Der Wert hängt von den sechs Einträgen ab und ist keine Wahrscheinlichkeit.

</details>

## Daten und Lizenzen

[Urheber, Bearbeitungen und Prüfsummen](../practical-data/fieldwork/SOURCES.txt)

- 17 · [HRF](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.microaneurysms)
- 18 · [Kidney](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.kidney)
- 19 · [Chelsea](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.chelsea)
- 20 · [Retina](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina)
- 21 · [UCI HAR](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones)
- 22 · [Iris](https://archive.ics.uci.edu/dataset/53/iris)
- 23 · [Wine](https://archive.ics.uci.edu/dataset/109/wine)
- 24 · [Zoo](https://archive.ics.uci.edu/dataset/111/zoo)
