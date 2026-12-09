# Eine Maske zeichnen, einen Bereich segmentieren und Objekte zählen

[English](../image-annotation.md) · [Français](../fr/image-annotation.md) · [Nederlands](../nl/image-annotation.md) · **Deutsch**

Eine Maske beantwortet die Frage „Welche Pixel gehören zu meiner Region?“, ein Zählrahmen die Frage „Wo befindet sich ein einzelnes Objekt?“. Sie können beides für dasselbe Bild erstellen. Melden Sie sich im richtigen Arbeitsbereich an und wählen Sie auf dem Dashboard **Ein Bild annotieren**. Für Eigentümer ist das Werkzeug auch in der Bildgebungswerkstatt erreichbar.

```mermaid
flowchart TD
    I["Ein Bild auf diesem Gerät öffnen"]
    I --> B["Einen Bereich mit dem Pinsel zeichnen"]
    I --> S["Einen Startpunkt im Bereich wählen"]
    S --> T["Toleranz anpassen und gelben Vorschlag prüfen"]
    T --> A["Übernehmen oder anderen Startpunkt wählen"]
    A --> M["Maske prüfen und als PNG exportieren"]
    B --> M
    I --> C["Einen Rahmen pro Objekt zeichnen"]
    C --> Y["Zählrahmen als YOLO-Text exportieren"]
```

## Übung mit drei künstlichen Objekten

1. Wählen Sie **Beispiel ausprobieren**. Sie sehen drei helle Scheiben mit dunklerem Zentrum auf dunklem Hintergrund. Das Bild ist 192 × 128 Pixel groß. Legen Sie vorher fest, ob das Zentrum zum Objekt gehört, und wenden Sie die Regel auf alle drei Scheiben an.
2. Wählen Sie **Einen zusammenhängenden Bereich auswählen**. Klicken Sie in den hellen Ring der ersten Scheibe. Bei **0** werden nur verbundene Pixel mit derselben Helligkeit vorgeschlagen. Bei **255** wird das ganze Bild vorgeschlagen. Probieren Sie beides aus und wählen Sie dann einen Wert, der dem Umriss folgt. Die Zahl beim Vorschlag ist die Fläche in Pixeln.
3. Übernehmen Sie den gelben Vorschlag. Die akzeptierte Maske erscheint türkis. Ergänzen Sie ein fehlendes Zentrum mit dem Pinsel oder einem zweiten Startpunkt. Überschreitet die Auswahl eine Grenze, verwerfen Sie sie oder senken Sie zuerst die Toleranz. Mit Radierer oder **Letzte Änderung rückgängig machen** können Sie akzeptierte Bereiche korrigieren.
4. Wählen Sie das Rahmenwerkzeug und ziehen Sie um jede Scheibe ein passendes Rechteck. Der Zähler sollte **3** anzeigen. Jeder Rahmen steht für ein Objekt, auch wenn Rahmen einander überlappen. Eine Binärmaske allein unterscheidet zwei sich berührende Objekte nicht.
5. Exportieren Sie Beispielbild, Maske und Rahmen. Speichern Sie das Original unter `images/sample.png`, die Maske unter `masks/sample.png` und die Rahmen unter `labels/sample.txt`. Öffnen Sie das Original erneut und laden Sie die Maske. Ihre Ränder müssen auf denselben Scheiben liegen.

## Eigene Bilder verwenden

Der Editor öffnet PNG-Einzelbilder mit höchstens 4096 Pixeln je Seite und 80 MiB je Datei. Eine importierte Maske muss deckend und in Graustufen sein und dieselben Abmessungen haben. Exportierte Masken behalten die Originalauflösung bei. Schwarz (0) steht für Hintergrund, Weiß (255) für die markierte Region. Die Bearbeitung erfolgt lokal im Browser. Das Schließen des Tabs beendet die Sitzung. Verwenden Sie einen freigegebenen Speicherort und prüfen Sie vor dem Export den Downloadordner.

Auf einem freigegebenen Arbeitsplatz kann eine Fachkraft eine DICOM-Schicht oder ein unterstütztes TIFF in PNG umwandeln. Führen Sie den Befehl im Projektstamm aus. Bei einem NIfTI-Volumen wählt `--plane 3` die vierte Schicht. Verwenden Sie einen neuen Dateinamen in einem zulässigen privaten Ordner.

```sh
cd imaging
uv run --locked python -m workshop_ml.annotation_image /private/slice.dcm /private/slice.png
```

Die Konvertierung behält das Pixelraster der Schicht bei und erzeugt eine 8-Bit-RGB-Vorschau. Bei höheren Bittiefen werden Intensitäten anhand von Perzentilen skaliert. Pixelabstände, Volumengeometrie und ursprüngliche Intensitätseinheiten bleiben in der Quelldatei. Halten Sie Quelle, Schicht und Studienfenster fest. Prüfen Sie vor der Weitergabe eingebrannten Text. Verwenden Sie das PNG-Paar für das 2D-Training.

## Eine Annotation einordnen

- **Pinsel oder zusammenhängender Bereich?** Bei unregelmäßigen Rändern oder benachbartem Gewebe ähnlicher Helligkeit eignet sich der Pinsel. Das Werkzeug vergleicht jeden Pixel mit der Helligkeit des Startpunkts und folgt Nachbarn oben, unten, links und rechts. Ergebnis und Grenzen hängen von Startpunkt, Darstellung und Toleranz ab. Prüfen Sie die Kontur vor der Verwendung als Trainingsannotation.
- **Tastatur** — wechseln Sie mit Tab zum Bild, gehen Sie mit den Pfeiltasten je einen Pixel weiter und malen, löschen oder wählen Sie den Startpunkt mit der Leertaste. Für einen Rahmen markieren Sie beide gegenüberliegenden Ecken mit der Leertaste.
- **Zählformat** — jede YOLO-Zeile enthält `class x_center y_center width height` mit auf die Bildgröße normierten Koordinaten. Alle Rahmen verwenden Klasse `0`. Eine leere Datei bezeichnet null annotierte Objekte. Führen Sie diese Klasse im Datensatz auf und trennen Sie Bilder, Masken und Rahmen in eigene Ordner. [Trainingsdaten vorbereiten](federation.md) · [Ergebnis prüfen](model-validation.md)
