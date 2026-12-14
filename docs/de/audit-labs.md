# Aufgaben 25–32 · Ergebnisse auf den Prüfstand stellen

[English](../audit-labs.md) · [Français](../fr/audit-labs.md) · [Nederlands](../nl/audit-labs.md) · **Deutsch**

[Aufgaben 1–8](drift-lab.md) · [Aufgaben 9–16](more-labs.md) · [Aufgaben 17–24](advanced-labs.md)

Wählen Sie eine Aufgabe. Nutzen Sie die Tabelle für eine Vorhersage und klappen Sie danach die Lösung auf. Mit aktiviertem JavaScript können Sie Einstellungen ändern und Ihr Protokoll herunterladen. Offline öffnen Sie `docs/drift-lab.html`.

Die Tabellen verwenden kleine öffentliche Datenausschnitte. Rahmen, simulierte Fehler und zu prüfende Aussagen haben wir für die Übungen erstellt. Führen Sie die Befehle mit den mitgelieferten Daten im Verzeichnis `imaging/` aus. Beim ersten Start kann `uv` Abhängigkeiten herunterladen.

## 25. Drei Münzen, vier Treffer

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/stitch)

Ein simulierter Detektor erfasst die mittlere Münze auf diesem Foto von Münzen aus Pompeji zweimal. Wählen Sie die höchste angebotene IoU-Schwelle, bei der jede Münze nur einmal zählt.

> Die beiden mittleren Rahmen sind gleich hoch. Ihre Schnittfläche ist 38 Pixel breit, ihre Vereinigungsfläche 56 Pixel. Ab der gewählten Schwelle bleibt der Treffer mit dem höheren Wert erhalten.

![Drei Münzen aus Pompeji](../practical-data/audit/coins.png)

| IoU-Schwelle | Verbleibende Rahmen |
| --- | --- |
| 0,4 | 3 |
| 0,6 | 3 |
| 0,8 | 4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals stitch
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie 0,6. Der Quotient 38/56 beträgt rund 0,679. Bei 0,4 und 0,6 fasst die Software die beiden mittleren Rahmen aus verschiedenen Kacheln zusammen. Bei 0,8 bleiben alle vier Rahmen erhalten.

Die Kacheln beginnen in den Spalten 0 und 52. Der Treffer mit 0,95 hat Vorrang vor dem mit 0,80. Die Software vergleicht Treffer derselben Klasse aus unterschiedlichen Kacheln. Zwei benachbarte Objekte aus derselben Kachel bleiben getrennt.

</details>

## 26. Den Rahmen um den Adler beim Zuschneiden erhalten

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/crop)

Der Rahmen um den Adler reicht von (110, 81) bis (197, 302). Der 160 × 250 Pixel große Ausschnitt beginnt bei (80, 60). Welche Werte müssen Sie abziehen, damit der Rahmen am Vogel an derselben Stelle bleibt?

> Die linke obere Ecke des Ausschnitts wird zu (0, 0). Verschieben Sie beide Rahmenecken um denselben Betrag.

![Adler auf einer Stange](../practical-data/audit/eagle.png)

| Von x abziehen (px) | Von y abziehen (px) | Lokaler Rahmen |
| --- | --- | --- |
| 0 | 0 | (110, 81) → (197, 302) |
| 0 | 60 | (110, 21) → (197, 242) |
| 60 | 0 | (50, 81) → (137, 302) |
| 60 | 60 | (50, 21) → (137, 242) |
| 80 | 0 | (30, 81) → (117, 302) |
| 80 | 60 | (30, 21) → (117, 242) |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals crop
```

<details>
<summary>Musterlösung anzeigen</summary>

Ziehen Sie 80 von x und 60 von y ab. Der Rahmen reicht nun von (30, 21) bis (117, 242). Wenn Sie auf beiden Achsen 60 abziehen, liegt er ebenfalls im Bild, aber 20 Pixel zu weit rechts.

Die Software prüft die Grenzen und die Reihenfolge der Koordinaten. Die Übung prüft zusätzlich die Lage relativ zum ursprünglichen Rahmen. Der angezeigte Fehler summiert die absoluten Abweichungen beider Achsen.

</details>

## 27. Kann ein besserer Dice-Wert eine fehlende Ziffer verdecken?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/paired)

Bei den sechs Semeion-Ziffern beträgt der mittlere Dice-Wert anfangs 0,7809. Wählen Sie die Variante, die den Mittelwert erhöht und mit jeder ursprünglichen Ziffer mindestens ein Pixel gemeinsam hat.

> Vergleichen Sie die Streifen Ziffer für Ziffer. Im Mittelwert kann eine leere Vorhersage für eine Ziffer leicht untergehen.

![Ursprüngliche Ziffern](../practical-data/audit/digits.png)

| Variante | Mittlerer Dice-Wert | Ziffern ohne Überlappung |
| --- | --- | --- |
| A | 0,8333 | 1 |
| B | 0,8064 | 0 |
| C | 0,6552 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals paired
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie B. Der mittlere Dice-Wert steigt auf 0,8064 und bei allen sechs Ziffern bleibt eine Überlappung erhalten. A erreicht 0,8333, löscht aber die Null. C erhält alle Ziffern, liegt jedoch unter dem Ausgangswert.

Die ursprünglichen Schriftpixel bilden die Referenzmasken. Wir löschen jede dritte Spalte, für den Ausgangswert ab der ersten und für B ab der zweiten. C löscht jede zweite Spalte. Im gepaarten Vergleich zählt jede Ziffer einmal. Die Auslassungen sind simuliert.

</details>

## 28. Was beschreibt das Label eines Landsat-Ausschnitts?

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/target)

Jeder Ausschnitt von 3 × 3 Pixeln hat vier Spektralbänder und nur ein Label für das mittlere Pixel. Welche Aufgabe unterstützen diese Annotationen und in welchem Band ist der mittlere Pixelwert im ersten Ausschnitt am höchsten?

> Die Bodenklasse im Zentrum verrät weder die Kontur noch die Anzahl der Objekte. Vergleichen Sie die vier Werte im Zentrum.

| Band | Mittleres Pixel |
| --- | --- |
| 1 | 92 |
| 2 | 112 |
| 3 | 118 |
| 4 | 85 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals target
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie Klassifikation und Band 3. Im Zentrum steht 118, in den übrigen Bändern 92, 112 und 85. Für jeden der sechs Ausschnitte ist eine Zielklasse bekannt.

Die Attribute 17 bis 20 jeder Zeile beschreiben das Zentrum. Die Profilprüfung ermittelt die verfügbare Annotationsart. Sie kann weder die Klassen der acht Nachbarpixel ableiten noch garantieren, dass ein Modell vier Bänder verarbeitet.

</details>

## 29. Eine unvollständige Getreidelieferung ergänzen

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/balance)

Seeds enthält 70 Körner je Klasse. Nach einem simulierten Ausfall verbleiben 70, 50 und 30. Ergänzen Sie möglichst wenige Zeilen der dritten Klasse, bis die größte Abweichung höchstens 8 Prozentpunkte beträgt.

> Berechnen Sie nach jeder Ergänzung die Anteile mit der neuen Gesamtzahl. Vergleichen Sie jeden Anteil mit einem Drittel.

| Ergänzte Zeilen | Anzahlen je Klasse | Größte Abweichung (Punkte) |
| --- | --- | --- |
| 0 | 70 / 50 / 30 | 13,3333 |
| 10 | 70 / 50 / 40 | 10,4167 |
| 20 | 70 / 50 / 50 | 7,8431 |
| 30 | 70 / 50 / 60 | 5,5556 |
| 40 | 70 / 50 / 70 | 7,0175 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals balance
```

<details>
<summary>Musterlösung anzeigen</summary>

Ergänzen Sie 20 Zeilen. Bei 70, 50 und 50 Körnern beträgt der Anteil der ersten Klasse 70/170. Die Abweichung von einem Drittel liegt bei rund 7,84 Punkten. Bei 10 zusätzlichen Zeilen beträgt sie noch 10,42 Punkte.

Probieren Sie anschließend 30 und 40 Zeilen. Die Abweichung steigt wieder, weil die zweite Klasse unterrepräsentiert bleibt. Die Grenze von 8 Punkten gilt für diese Übung. Eine Verschiebung der Anteile allein belegt keine gezielte Datenmanipulation.

</details>

## 30. Genauigkeit vor der Verschlüsselung erhalten

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/fixed)

Teilen Sie die drei Airfoil-Pegel 126,201, 125,201 und 125,951 dB durch dieselbe Zahl. Finden Sie den Divisor, der die Werte im Bereich von −32 bis 32 und den maximalen Rekonstruktionsfehler unter 1 µdB hält.

> Der Kodierer multipliziert mit 2²⁰ und rundet auf die nächste ganze Zahl. Rechnen Sie vor der Fehlermessung wieder in die ursprüngliche Einheit um.

| Divisor | Maximum nach Division | Maximaler Fehler (µdB) |
| --- | --- | --- |
| 1 | 126,201 | Außerhalb des Bereichs |
| 2 | 63,1005 | Außerhalb des Bereichs |
| 4 | 31,55025 | 0,2136 |
| 8 | 15,77512 | 3,6011 |
| 16 | 7,88756 | 4,0283 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals fixed
```

<details>
<summary>Musterlösung anzeigen</summary>

Teilen Sie durch 4. Das Maximum sinkt auf 31,55025 und der größte Fehler beträgt etwa 0,2136 µdB. Bei Division durch 2 liegen die Werte außerhalb des Bereichs. Bei Division durch 8 steigt der Fehler auf 3,6011 µdB.

Die Übung nutzt die Festkommakodierung vor der verschlüsselten Aggregation. Die Schallpegel dienen als Zahlenbeispiele. Es findet weder eine Verschlüsselung noch eine akustische Mittelung statt.

</details>

## 31. Die richtige Zahl in der falschen Spalte

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/cell)

Für den 1. Januar 2011 um Mitternacht verzeichnet Bike Sharing 13 Ausleihen durch registrierte Personen. Finden Sie die zugehörige Zelle. Zählen Sie Zeilen und Spalten einschließlich der Überschriften ab 1.

> Die Zahl 13 kommt zweimal vor. Prüfen Sie links die Uhrzeit und oben die Nutzergruppe.

| Stunde | Gelegenheitskunden | Registrierte | Gesamt |
| --- | --- | --- | --- |
| 0 | 3 | 13 | 16 |
| 1 | 8 | 32 | 40 |
| 2 | 5 | 27 | 32 |
| 3 | 3 | 10 | 13 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals cell
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie Zeile 2, Spalte 3. In Zeile 5, Spalte 4 steht dieselbe Zahl für alle Ausleihen um 3 Uhr. Die Prüfung lehnt diese zweite Zelle ab.

Die Übung überträgt vier CSV-Zeilen in eine Tabelle. Die Software prüft Wert, Überschriften und verbundene Zellen. Die Qualität der optischen Zeichenerkennung wird dabei nicht gemessen.

</details>

## 32. Eine Zahl in einer Zusammenfassung belegen

[Interaktive Aufgabe öffnen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/citation)

Wie viele Meilen pro Gallone schafft der Chevrolet Chevelle Malibu laut Auto MPG? Wählen Sie den Wert und einen Auszug, der nur diesen Eintrag bezeichnet und die angegebene Zahl enthält.

> Die Einträge für Chevrolet und Plymouth teilen sich mehrere Wörter und Zahlen. Lesen Sie jeden Auszug für sich.

| # | Quelldaten |
| --- | --- |
| 1 | chevrolet chevelle malibu · 8 cyl · 18 mpg |
| 2 | buick skylark 320 · 8 cyl · 15 mpg |
| 3 | plymouth satellite · 8 cyl · 18 mpg |

| # | Auszug |
| --- | --- |
| A | 8 cyl · 18 mpg |
| B | chevrolet chevelle malibu |
| C | malibu · 8 cyl · 18 mpg |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals citation
```

<details>
<summary>Musterlösung anzeigen</summary>

Wählen Sie C und 18 mpg. Auszug A kommt auch beim Plymouth vor. B nennt das richtige Fahrzeug, lässt den Wert aber aus. C verbindet das Modell mit der Zahl 18.

Die Auszüge geben die Datenfelder in Kurzform wieder. Die Software prüft, ob der Beleg eindeutig ist und die genannten Zahlen enthält. Die inhaltliche Aussage muss ein Mensch prüfen. Es kommt kein generatives Modell zum Einsatz.

</details>

## Daten und Lizenzen

[Urheber, Bearbeitungen und Prüfsummen](../practical-data/audit/SOURCES.txt)

- 25 · [Coins](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.coins)
- 26 · [Eagle](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.eagle)
- 27 · [Semeion Handwritten Digit](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
- 28 · [Statlog (Landsat Satellite)](https://archive.ics.uci.edu/dataset/146/statlog+landsat+satellite)
- 29 · [Seeds](https://archive.ics.uci.edu/dataset/236/seeds)
- 30 · [Airfoil Self-Noise](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise)
- 31 · [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset)
- 32 · [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg)
