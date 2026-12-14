# Übungen 9–16 zur Bildanalyse

[English](../more-labs.md) · [Français](../fr/more-labs.md) · [Nederlands](../nl/more-labs.md) · **Deutsch**

Sie können mit jeder Aufgabe beginnen oder zu den [Übungen 1–8](drift-lab.md) zurückkehren. Öffnen Sie für die Offline-Nutzung `docs/drift-lab.html` in Ihrer lokalen Projektkopie mit aktiviertem JavaScript. Ändern Sie eine Einstellung und beobachten Sie die Ergebnisse. Sie können die Lösung jederzeit aufklappen. Eine Aufgabe zählt erst als abgeschlossen, wenn Sie die richtigen Einstellungen mit **Prüfen** bestätigt haben. Laden Sie das gemeinsame Protokoll vor dem Neuladen der Seite als Markdown-Datei herunter.

[Aufgaben 17–24](advanced-labs.md) · [Aufgaben 25–32](audit-labs.md) · Finden Sie den Pinguin, ohne seinen Namen einzugeben?

Der Browser zeigt vorberechnete Ergebnisse. Um die Werte selbst zu berechnen, führen Sie den jeweiligen Befehl im Verzeichnis `imaging/` aus. Beim ersten Start lädt `uv` gegebenenfalls Pakete herunter. Die Beispieldaten liegen im Projekt.

## 9. Welche Ebene enthält die meisten hellen Pixel?

[Vergleichen Sie die Ebenen 0, 1 und 2](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/planes) aus der mikroskopischen Bildserie `cells3d`. Sie entsprechen den ursprünglichen Tiefen 22, 34 und 46. Für alle drei gilt dieselbe Grauwertskala. Wählen Sie die Ebene mit den meisten Pixeln, deren angezeigter Wert mindestens 128 beträgt.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals planes
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie **Ebene 1**. In Tiefe 34 erreichen 21.734 Pixel die Schwelle. Wechseln Sie zur Ebene 2 mit 8.547 hellen Pixeln und dann zur Ebene 0 mit 7.057. Einzelne leuchtende Punkte verraten wenig über die Größe der hellen Fläche.

</details>

## 10. Wie viel Überlappung braucht eine Kachel?

[Verändern Sie das Kachelraster auf der Hubble-Aufnahme der Galaxie IC 1776](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/tiles). Die Kacheln messen vor dem Zuschnitt am Bildrand 704 × 704 Pixel. Wählen Sie unter 0, 48, 96, 144 und 192 Pixeln die kleinste Überlappung, bei der eine Kachel das ganze markierte Rechteck enthält. Achten Sie auf dessen linke Kante bei Spalte 608.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals tiles
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie **96 Pixel**. Die zweite Kachel beginnt bei 704 − 96 = 608. Damit erfasst sie alle Spalten von 608 bis 831 und alle Zeilen von 272 bis 511. Versuchen Sie es mit 48 Pixeln. Dann beginnt die zweite Kachel erst bei Spalte 656 und der ersten fehlt der rechte Teil des Rechtecks.

</details>

## 11. Wie weit darf der Rahmen verrutschen?

[Verschieben Sie den simulierten Rahmen um die Kaffeetasse nach rechts](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/boxes). Der von Hand eingezeichnete Referenzrahmen bleibt stehen. Gesucht ist die größte Verschiebung, die bei einer IoU-Schwelle von 0,50 noch als Treffer zählt und bei 0,75 durchfällt. Die IoU ist der Anteil der gemeinsamen Fläche an der insgesamt abgedeckten Fläche.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals boxes
```

<details>
<summary>Lösung anzeigen</summary>

Stellen Sie **80 Pixel** ein. Beide Rahmen sind 240 Pixel breit und gleich hoch. Bei dieser Verschiebung überlappen sie sich auf 160 von insgesamt 320 Pixeln Breite. Der Wert 160 / 320 = 0,50 genügt für die erste Schwelle. Probieren Sie 90 Pixel aus. Die Anzahl bleibt bei einer Tasse, doch nun verfehlt der Rahmen beide Schwellen.

</details>

## 12. Wo unterscheiden sich die Bewertungen?

[Vergleichen Sie zwei Regeln für die Pferdesilhouette](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/agreement). Das Raster hat vier Zeilen und vier Spalten. Regel A bewertet eine Kachel ab 20 % schwarzen Pixeln als positiv. Stellen Sie die Schwelle für B so ein, dass die beiden Regeln bei genau einer Kachel voneinander abweichen. Zählen Sie zeilenweise von links oben.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals agreement
```

<details>
<summary>Lösung anzeigen</summary>

Stellen Sie **B auf 30 %**. Kachel 10 in der dritten Zeile enthält rund 28,7 % schwarze Pixel. A bewertet sie als positiv und B als negativ. Bei 15 von 16 Kacheln stimmen beide überein. Cohens Kappa beträgt rund 0,871. Setzen Sie B auf 20 %. Identische Regeln ergeben vollständige Übereinstimmung. Ob die Regeln sachlich richtig sind, bleibt offen.

</details>

## 13. Sind alle sieben Klassen vertreten?

[Vervollständigen Sie die Beschriftung der Farbfelder](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/coverage). Jedes Feld zeigt die mittlere Farbe eines 3 × 3 Pixel großen Ausschnitts aus dem UCI-Datensatz *Image Segmentation*. Am Ende soll jedes Bild ein Label haben und jede der sieben Klassen mindestens einmal vorkommen. Beobachten Sie beide Zähler getrennt.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals coverage
```

<details>
<summary>Lösung anzeigen</summary>

Stellen Sie das Label **`window`** wieder her und fügen Sie das bereits beschriftete Beispiel **`grass`** hinzu. Entfernen Sie anschließend nur das Bild mit Gras. In der Befehlsausgabe lautet der Status weiterhin `ready`, weil alle sechs vorhandenen Bilder ein Label haben. Die Klassenliste zeigt, warum die Aufgabe damit noch nicht gelöst ist.

</details>

## 14. Wie viel Gewicht hat jede Insel?

[Lassen Sie einen der drei simulierten Standorte weg](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/federated). Die Zahlen stammen aus dem Datensatz *Palmer Penguins*. Auf Biscoe wurden 168 Pinguine erfasst, auf Dream 124 und auf Torgersen 52. Zunächst zählt jede Beobachtung gleich viel. Sorgen Sie dafür, dass jeder verbleibende Standort 50 % des Gesamtgewichts erhält.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals federated
```

<details>
<summary>Lösung anzeigen</summary>

Lassen Sie **Biscoe** weg und **aktivieren Sie die Obergrenze**. Das Gewicht eines Standorts ist höchstens so groß wie die Summe der Beobachtungen aller anderen aktiven Standorte. Dream und Torgersen erhalten je 52 von 104 Gewichtseinheiten. Probieren Sie es ohne Torgersen. Jetzt erhalten Biscoe und Dream je 124. Die ursprünglichen Beobachtungszahlen bleiben erhalten.

</details>

## 15. Wann lösen zwei Meldungen die Quarantäne aus?

[Stellen Sie Toleranz und Quorum ein](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/quorum). Für dieselbe Stunde in Peking liegen Feinstaubmesswerte von 3, 6 und 9 µg/m³ vor. Die simulierte Vorhersage beträgt überall 4 µg/m³. Eine Station meldet nur absolute Fehler oberhalb der Toleranz. Wählen Sie die größte ganze Zahl von 0 bis 5, bei der genau zwei Stationen eine Abweichung melden. Sollen zwei oder drei Meldungen erforderlich sein, damit die Quarantäne greift?

```sh
uv run --locked --only-group demo python -m benchmarks.practicals quorum
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie **Toleranz 1 und Quorum 2**. In Changping beträgt der Fehler genau 1. Nur Gucheng und Dongsi melden eine Abweichung, weil ihre Fehler von 2 und 5 über der Toleranz liegen. Erhöhen Sie die Toleranz auf 2. Jetzt meldet nur noch Dongsi eine Abweichung. Diese Schwellen dienen ausschließlich der simulierten Abstimmung.

</details>

## 16. Welche Suchbegriffe sind öffentlich zulässig?

[Stellen Sie eine Suchanfrage zum Mikroskopbild von David Root zusammen](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/topic). Wählen Sie drei englische Begriffe für die Segmentierung von Zellkernen. Vergleichen Sie Ihre lokale Auswahl mit der zulässigen öffentlichen Anfrage. Die Prüfung läuft offline. Bild und Suchbegriffe bleiben auf Ihrem Rechner.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals topic
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie **`microscopy nuclei segmentation`** und entfernen Sie das Häkchen bei **`ALPHA_17`**. Aktivieren Sie den erfundenen internen Code anschließend erneut. Die Funktion `guardrails.public_topic` prüft alle Wörter gegen die öffentliche Wortliste. Ein einziges unbekanntes Wort blockiert die gesamte Anfrage.

</details>

## Quellen und Aufbereitung

[9–10 · Mikroskopie und Hubble-Aufnahme](../practical-data/views/SOURCES.txt) · [11–12 · Kaffeetasse und Pferdesilhouette](../practical-data/review/SOURCES.txt) · [13–14 · Bildbereiche und Pinguine](../practical-data/partitions/SOURCES.txt) · [15–16 · Messstationen und Zellkerne](../practical-data/decisions/SOURCES.txt)
