# Übungen 1–8 zur Bildanalyse

[English](../drift-lab.md) · [Français](../fr/drift-lab.md) · [Nederlands](../nl/drift-lab.md) · **Deutsch**

[Öffnen Sie die 32 Praxisaufgaben](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/swap). Für die Offline-Nutzung öffnen Sie `docs/drift-lab.html` aus Ihrer lokalen Projektkopie. Aktivieren Sie JavaScript, probieren Sie eine Einstellung aus und klicken Sie auf **Prüfen**. Beim Sprachwechsel bleibt Ihre Arbeit erhalten. Laden Sie das Protokoll mit den abgeschlossenen Praxisaufgaben als Markdown-Datei herunter, bevor Sie die Seite neu laden. Beim Neuladen werden Ihre Antworten gelöscht.

Sie können mit jeder Übung beginnen. [Vergleichen Sie drei Schichten einer Mikroskopaufnahme](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/planes) oder lesen Sie die [Anleitung zu den Übungen 9–16](more-labs.md). Alle vier Reihen nutzen ein gemeinsames Protokoll. [Aufgaben 17–24](advanced-labs.md) · [Aufgaben 25–32](audit-labs.md)

Der Browser nutzt vorab berechnete Ergebnisse. Sie können die folgenden Befehle auch mit `uv` im Verzeichnis `imaging/` ausführen. Beim ersten Start lädt `uv` gegebenenfalls Pakete herunter. `drift_demo` vergleicht synthetische Bilder und Masken. Für die Praxisaufgaben 3, 7 und 8 verwendet `practicals` [öffentliche Beispiele und Annotationen](../practical-data/SOURCES.txt). Die Erkennungen, Verschiebungen und Duplikate sind simuliert. Sie brauchen weder Patientendaten noch ein trainiertes Modell oder ein Krankenhauskonto.

Die Pfeile führen vom Referenzzeitraum zum aktuellen Zeitraum. `S/*` steht für den gesamten Standort, `S/A` und `S/B` für die beiden Kameras. Der Dice-Wert misst die Überlappung der Masken. Bei einem positiven Bild bedeutet 1 vollständige Übereinstimmung und 0 keinerlei Überlappung.

## 1. Welche Kamera muss geprüft werden?

Der Dice-Wert für den Standort bleibt bei 0,5. Vergleichen Sie den Standort mit den Kameras A und B. Wählen Sie die Kamera aus, die einen ganzen Punkt verliert. Stellen Sie den zulässigen Rückgang so ein, dass nur diese Kamera eine Prüfung auslöst.

| Gerät | Intensität | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

> **Zusatzversuch**
>
> Setzen Sie die Grenze auf 1. Genügt es für eine Prüfung, die Grenze zu erreichen?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie A und stellen Sie einen zulässigen Rückgang von weniger als 1 ein. Bei A fällt der Wert von 1 auf 0, bei B steigt er von 0 auf 1. Im Standortmittel gleichen sich die Änderungen aus. Eine Grenze von 1 lässt den gesamten Rückgang zu.

</details>

## 2. Stellen Sie den Kontrast wieder her

[Regeln Sie die Intensität beider Bildhälften](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/contrast) so, dass das Bild einen Mittelwert von 60 und einen Kontrast von 50 erreicht. Beobachten Sie den Mittelwert, wenn Sie den einen Wert erhöhen und den anderen um denselben Betrag senken.

> **Zusatzversuch**
>
> Probieren Sie 50 und 70 aus. Vergleichen Sie das Bild mit der Referenz.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Lösung anzeigen</summary>

Stellen Sie die dunkle Hälfte auf 10 und die helle Hälfte auf 110 ein. Beide Werte liegen 50 Einheiten vom Mittelwert entfernt. Bei 50 und 70 bleibt der Mittelwert bei 60 und der Kontrast sinkt auf 10.

</details>

## 3. Stimmt die Anzahl trotz falscher Markierungen?

[Betrachten Sie die Mikroskopaufnahme aus BBBC039](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/false-alarm). Ein simulierter Detektor zeichnet Rahmen um Zellkerne. Probieren Sie die Konfidenzschwellen 0,4, 0,6 und 0,8 aus. Mit dem Kontrollkästchen können Sie ein bestätigtes Artefakt ausschließen. Finden Sie alle 12 annotierten Zellkerne ohne überzählige Rahmen.

> **Zusatzversuch**
>
> Lassen Sie das Artefakt bei 0,6 stehen. Vergleichen Sie die durchgezogenen Rahmen mit den gestrichelten Annotationen, besonders bei den beiden Zellkernen links unten.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
uv run --locked --only-group demo python -m benchmarks.practicals nuclei
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie 0,4 und schließen Sie das Artefakt aus. Der letzte Zellkern erhält den Wert 0,45 und die Fehlerkennung 0,65. Bei 0,6 sehen Sie ebenfalls 12 Rahmen. Ein Zellkern fehlt und ein Rahmen ist überzählig. Das synthetische Beispiel aus `drift_demo` misst einen anderen Fehler. Der Wert von `false_alarm` steigt von 0 auf 1, wenn eine Markierung auf einem negativen Bild erscheint.

</details>

## 4. Ordnen Sie die Kamerakennungen zu

[Weisen Sie jeder Kennung einen Zeitraum zu](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/replacement). Nutzen Sie dazu die beiden Zeilen im Bericht und halten Sie die Zeitreihen getrennt.

> **Zusatzversuch**
>
> Lesen Sie nur die Standortzeile. Können Sie daraus ableiten, welche Kennung verschwunden ist?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Lösung anzeigen</summary>

Ordnen Sie `S/old` dem Referenzzeitraum und `S/new` dem aktuellen Zeitraum zu. Für den Standort gibt es in beiden Zeiträumen einen Wert. Prüfen Sie Bestand und alternative Gerätenamen, bevor Sie auf einen Austausch der Kamera schließen.

</details>

## 5. Ermitteln Sie die Fehlalarmrate

[Stellen Sie die Anzahl der negativen Bilder](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/missing) mit und ohne Fehlalarm ein. Ziel sind insgesamt vier negative Bilder und eine Fehlalarmrate von 25 %.

> **Zusatzversuch**
>
> Setzen Sie beide Zahlen auf null und fügen Sie dann ein negatives Bild ohne Alarm hinzu.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie drei negative Bilder ohne Alarm und eines mit Alarm. Das ergibt einen Anteil von 1/4. Ohne negative Bilder ist die Rate undefiniert (`null`). Ein einzelnes negatives Bild ohne Alarm ergibt 0 %. Der Bericht für die synthetischen Bilder zeigt diese beiden Fälle in umgekehrter Reihenfolge.

</details>

## 6. Gewichten Sie beide Personen gleich

[Ordnen Sie jedes der drei Bilder P1 oder P2 zu](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/weights). Zwei Bilder stammen von P1 und eines von P2. Der Mittelwert über beide Personen soll 50 betragen.

> **Zusatzversuch**
>
> Weisen Sie das Bild mit der Intensität 30 der Person P2 zu. Welcher Mittelwert bleibt gleich?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Lösung anzeigen</summary>

Ordnen Sie P1 die Werte 10 und 30 zu und P2 den Wert 80. Die Mittelwerte pro Person liegen bei 20 und 80. Ihr Mittelwert beträgt 50. Der Mittelwert über alle Bilder bleibt bei jeder Zuordnung 40.

</details>

## 7. Verschieben Sie Risse und ein Stück Himmel

[Verschieben Sie beide vorhergesagten Masken nach rechts](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/disjoint) über die Risse von NCCD-PF und den Himmel von SkyFinder. Finden Sie die kleinste Verschiebung in ganzen Pixeln, bei der der Dice-Wert für die Risse unter 0,5 fällt und für den Himmel über 0,95 bleibt. Links erhalten die frei gewordenen Pixel den Wert null. Rechts entfällt alles außerhalb des Bildes.

> **Zusatzversuch**
>
> Vergleichen Sie die Verschiebung um einen Pixel mit der um zwei Pixel. Welche Fläche verliert mehr Überlappung?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
uv run --locked --only-group demo python -m benchmarks.practicals masks
```

<details>
<summary>Lösung anzeigen</summary>

Bei zwei Pixeln beträgt der Dice-Wert rund 0,365 für die schmalen Risse und 0,996 für die große Himmelsfläche. Bei einem Pixel erreichen die Risse noch 0,682. Im synthetischen Beispiel liegt die Maske auf der falschen Bildhälfte und verfehlt das Ziel ganz. Damit steigt `no_overlap` auf 1.

</details>

## 8. Erkennen Sie eine veränderte Kopie

[Vergleichen Sie vier Varianten einer handgeschriebenen 3](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/stable) mit dem Trainingsbild aus dem UCI-Datensatz. Wählen Sie zuerst die Kopie aus, die nur bei der Prüfung der Ausrichtung auffällt. Wählen Sie dann die Ziffer aus dem Testdatensatz, bei der keine der drei Prüfungen eine Übereinstimmung findet.

> **Zusatzversuch**
>
> Vergleichen Sie die exakte Kopie `A.png` mit `B.bmp`, demselben Bild in einem anderen Dateiformat. Achten Sie auf den Datei- und den Pixelvergleich.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
uv run --locked --only-group demo python -m benchmarks.practicals digits
```

<details>
<summary>Lösung anzeigen</summary>

Wählen Sie zuerst das Spiegelbild `C.png`, dann `D.png`, die handgeschriebene 3 aus dem Testdatensatz. Beim Formatwechsel ändert sich die Datei und die Pixel bleiben gleich. Beim Spiegeln ändern sich die Pixelpositionen. Auch im synthetischen Beispiel ändert sich die Position, während Intensität, Kontrast und Dice-Wert gleich bleiben.

</details>

## Legen Sie selbst eine Prüfgrenze fest

Führen Sie beide Befehle einzeln aus. Der Dice-Wert von A sinkt um einen ganzen Punkt. Der erste Befehl lässt diesen Grenzwert zu und endet mit Code `0`. Der zweite gibt den Bericht aus und fordert mit Code `3` eine Prüfung an. Suchen Sie bei `S/A` nach `review.outside_limits`. Die Grenzwerte dienen nur dieser Übung.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Sehen Sie sich an, [wie das Programm synthetische Bilder erzeugt](https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/drift_demo.py). Offline finden Sie den Code in Ihrer lokalen Projektkopie unter `imaging/benchmarks/drift_demo.py`.

Nach einer Änderung an einem synthetischen Szenario können Sie `docs/drift-data.js` im Verzeichnis `imaging/` mit `uv run --locked --only-group demo python -m benchmarks.drift_lab` neu erzeugen. Der Test in `test_drift_demo.py` berechnet die Daten erneut und vergleicht sie mit der Datei, die der Browser einliest. Um die Beispiele aus den mitgelieferten öffentlichen Dateien neu zu berechnen, verwenden Sie `uv run --locked --only-group demo python -m benchmarks.practicals rebuild`.

[Aufgaben im Portal ausprobieren](first-visit.md) · [Eigene lokale Manifeste nutzen](knowledge.md) · [Zurück zur Dokumentation](README.md)
