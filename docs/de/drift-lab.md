# Kann ein stabiler Wert ein Problem verdecken?

[English](../drift-lab.md) · [Français](../fr/drift-lab.md) · [Nederlands](../nl/drift-lab.md) · **Deutsch**

Zwei Kameras, eine gemeinsame Übersicht. Der Dice-Wert des Krankenhauses liegt wie beim letzten Mal bei 0,5. Vor dem nächsten Einsatz bleibt Zeit, eine Kamera zu prüfen. Welche wählen Sie?

[Lösen Sie die acht Rätsel im Browser](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/swap). Wählen Sie eine der drei Antworten, um die Erklärung zu lesen. Beim Sprachwechsel bleiben Ihre Antworten erhalten. Wenn Sie die Seite neu laden, werden die Antworten gelöscht.

Sie können auch offline spielen. Öffnen Sie dazu `docs/drift-lab.html` aus Ihrer lokalen Projektkopie in einem Browser mit aktiviertem JavaScript und wählen Sie Ihre Sprache. Das Quiz verwendet die Ergebnisse, die Python vorab aus synthetischen Bildern berechnet hat.

Vergleichen Sie unter **Bilder und Masken** die Annotation mit der Vorhersage. Finden Sie in Aufgabe 7 die beiden gleich großen Masken, die sich nicht überlappen.

Um die Ergebnisse selbst zu berechnen, führen Sie die folgenden Befehle im Verzeichnis `imaging/` aus. Sie benötigen dafür `uv`. Beim ersten Start lädt es gegebenenfalls die erforderlichen Pakete herunter. Jeder Befehl erzeugt kleine Bilder und Masken in einem temporären Verzeichnis, führt den Vergleich durch und entfernt die Dateien wieder. Die Vorhersagen sind simuliert. Sie brauchen weder Patientendaten noch ein trainiertes Modell oder ein Krankenhauskonto. Die Gruppe `demo` enthält nur die für diese Übungen benötigten Bildleser und Rechenwerkzeuge.

Die Pfeile führen vom Referenzzeitraum zum aktuellen Zeitraum. `S/*` steht für den gesamten Standort, `S/A` und `S/B` für die Geräte. `no_overlap` zeigt den Anteil vollständig verfehlter positiver Fälle. `false_alarm` zeigt den Anteil negativer Fälle mit positiver Vorhersage. Bei `null` gab es keine geeigneten Fälle. Die Vorschau rundet die Werte.

## 1. Welche Kamera prüfen Sie zuerst?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

| Gerät | Intensität | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

<details>
<summary>Antwort anzeigen</summary>

Beginnen Sie mit A. Der Dice-Wert fällt von 1 auf 0, während er bei B von 0 auf 1 steigt. Die Intensität steigt bei A von 30 auf 70 und fällt bei B um denselben Betrag. Die Mittelwerte des Standorts verdecken beide Änderungen. Prüfen Sie die Aufnahmeeinstellungen, bevor Sie auf eine Ursache schließen.

</details>

## 2. Zwei gleich helle Bilder

Das Bild wirkt blass. Die dunkelsten und hellsten Pixel hatten die Werte 10 und 110, jetzt sind es 50 und 70. [Welche Spalte ändert sich?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/contrast)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Antwort anzeigen</summary>

Der Mittelwert liegt beide Male bei 60. Der Kontrast sinkt von 50 auf 10. Der Dice-Wert bleibt in diesem Beispiel bei 1.

</details>

## 3. Perfekter Dice-Wert und trotzdem ein Fehlalarm?

Sie haben einen positiven und einen negativen Fall. Die positive Maske bleibt perfekt. Auf dem negativen Bild erscheint eine Markierung. [Wo sehen Sie das im Bericht?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/false-alarm)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
```

<details>
<summary>Antwort anzeigen</summary>

Ja. Der einzige positive Fall ist in beiden Zeiträumen perfekt segmentiert. Im zweiten Zeitraum markiert das Modell auch im negativen Fall eine Region. `false_alarm` steigt von 0 auf 1. Der Dice-Wert der positiven Fälle erfasst das nicht.

</details>

## 4. Wo ist die alte Kamera geblieben?

Das Team hat zwischen den Terminen eine Kamera ersetzt. [Dürfen Sie aus den beiden Zeilen eine längere Zeitreihe bilden?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/replacement)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Antwort anzeigen</summary>

Für den Standort liegt weiterhin ein Wert vor. `S/old` kommt jedoch nur im Referenzzeitraum vor und `S/new` nur im aktuellen Zeitraum. Prüfen Sie den Gerätebestand und die Kürzel, bevor Sie einen Trend ableiten.

</details>

## 5. Sind die Fehlalarme verschwunden?

Beim ersten Termin gab es einen negativen Fall, beim zweiten keinen. [Was sollte die letzte Spalte anzeigen?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/missing)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Antwort anzeigen</summary>

Bei `0->null` fehlen im zweiten Zeitraum negative Fälle. Erst wenn Sie solche Fälle ausgewertet haben, können Sie die Häufigkeit der Fehlalarme vergleichen.

</details>

## 6. Drei Bilder, zwei Personen. Liegt der Mittelwert bei 40 oder bei 50?

Eine Person hat zwei Bilder mit den Intensitäten 10 und 30 beigesteuert, die andere eines mit 80. [Wie vermeiden Sie, dass die erste Person doppelt zählt?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/weights)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Antwort anzeigen</summary>

Für die erste Person liegen zwei Bilder von verschiedenen Geräten mit den Intensitäten 10 und 30 vor. Für die zweite gibt es ein Bild mit dem Wert 80. Bei gleichem Gewicht pro Person ergibt sich (20 + 80) / 2 = 50. Der Mittelwert über alle Bilder wäre 40.

</details>

## 7. Die Maske liegt auf der falschen Hälfte

Nur eine Bildhälfte ist positiv. [Schneidet eine Maske auf der anderen Hälfte besser ab als eine Maske, die das ganze Bild bedeckt?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/disjoint)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
```

<details>
<summary>Antwort anzeigen</summary>

Die erste Vorhersage bedeckt das ganze Bild, obwohl nur die Hälfte positiv ist. Der Dice-Wert beträgt 2/3. Die nächste Maske ist genau so groß wie die Zielfläche, liegt aber auf der falschen Seite. Der Dice-Wert fällt auf 0 und `no_overlap` steigt auf 1.

</details>

## 8. Können unterschiedliche Bilder stabil wirken?

Verschieben Sie den hellen Bereich und seine Maske gemeinsam, ohne die Pixelwerte zu ändern. [Welche der fünf Messgrößen ändert sich?](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/stable)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
```

<details>
<summary>Antwort anzeigen</summary>

Die beiden Hälften haben sich verschoben. Die Intensität bleibt bei 60, der Kontrast bei 20 und der Dice-Wert bei 1. Diese Werte erfassen die Lage der Pixel nicht. Sehen Sie sich deshalb auch die Bilder an.

</details>

## Legen Sie selbst eine Prüfgrenze fest

Führen Sie beide Befehle einzeln aus. Der Dice-Wert von A sinkt um einen ganzen Punkt. Der erste Befehl lässt diesen Grenzwert zu und endet mit Code `0`. Der zweite gibt den Bericht aus und fordert mit Code `3` eine Prüfung an. Suchen Sie bei `S/A` nach `review.outside_limits`. Die Grenzwerte dienen nur dieser Übung.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Zum [Quellcode für die Übungsbilder](../../imaging/benchmarks/drift_demo.py).

Nach einer Änderung an einem Szenario können Sie `docs/drift-data.js` im Verzeichnis `imaging/` mit `uv run --locked --only-group demo python -m benchmarks.drift_lab` neu erzeugen. Der Test in `test_drift_demo.py` berechnet die Daten erneut und vergleicht sie mit der Datei, die das Quiz einliest.

[Aufgaben im Portal ausprobieren](first-visit.md) · [Eigene lokale Manifeste nutzen](knowledge.md) · [Zurück zur Dokumentation](README.md)
