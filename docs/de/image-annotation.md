# Eine Maske zeichnen, einen Bereich segmentieren und Objekte zählen

[English](../image-annotation.md) · [Français](../fr/image-annotation.md) · [Nederlands](../nl/image-annotation.md) · **Deutsch**

Eine Maske zeigt, welche Pixel zu einem Bereich gehören. Ein Zählrahmen markiert die Lage eines einzelnen Objekts. Sie können für dasselbe Bild beide Annotationen anlegen. Melden Sie sich im gewünschten Arbeitsbereich an und wählen Sie auf dem Dashboard **Ein Bild annotieren**. Eigentümer erreichen das Werkzeug auch über den Workshop für Bildgebung.

**Maskenrand prüfen.** Stellen Sie die **Deckkraft der Maske** zwischen 0 und 100 % ein, um das Bild unter der übernommenen Maske zu prüfen. Der gelbe Regionsvorschlag und die Zählrahmen bleiben sichtbar. Jedes neue Bild startet mit 52 %. Der PNG-Export verwendet weiterhin die Maskenpixel. [Anzeige von Label-Ebenen in napari](https://napari.org/stable/howtos/layers/labels.html#controls)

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

## Zwei Masken desselben Bildes vergleichen

Öffnen Sie das Bild und die Arbeitsmaske. Klappen Sie **Zwei Masken vergleichen** auf und wählen Sie eine zweite deckende PNG-Graustufenmaske mit denselben Abmessungen. Prüfen Sie, ob beide Masken dasselbe Bild und dieselbe Orientierung verwenden. Der Vergleich berücksichtigt den Vordergrund der Arbeitsmaske beim Export und alle positiven Grauwerte der zweiten Maske. Er zählt die Vordergrundpixel jeder Maske, die gemeinsamen Pixel und die Pixel, die nur in einer der beiden Masken liegen. Wählen Sie nach einer Bearbeitung **Vergleich neu berechnen**. Beim Öffnen eines neuen Bildes wird der Vergleich entfernt.

Wenden Sie bei einer 16-Bit-Maske die Vordergrundregel in der ursprünglichen Farbtiefe an und speichern Sie vor dem Öffnen oder Vergleichen ein 8-Bit-PNG mit den Werten 0 und 255. Eine Reduzierung auf 8 Bit vor der Binarisierung kann kleine positive Werte auf null abrunden.

Der Dice-Koeffizient ist das Doppelte der gemeinsamen Pixelzahl geteilt durch die Summe der beiden Vordergrundpixelzahlen. Bei zwei Masken mit jeweils zwei Pixeln und einem gemeinsamen Pixel beträgt er 0,5. Sind beide Masken leer, ist der Nenner null und das Ergebnis wird als undefiniert angezeigt. Dice misst die Überlappung auf diesem Raster. Für die Beurteilung einer Abweichung sind das Ausgangsbild und die Annotationsvorgaben maßgeblich. Der Dice-Wert erscheint mit höchstens drei Nachkommastellen. Die Zeichen < und > unterscheiden eine kleine positive Überlappung von null und eine fast vollständige Überlappung von eins. [ITK, LabelOverlapMeasuresImageFilter](https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1LabelOverlapMeasuresImageFilter.html) · [Maier-Hein et al., Metrics Reloaded, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/)

Ein Dice-Wert von null kann zwei Gründe haben. Entweder ist eine Maske leer oder die beiden markierten Bereiche haben kein gemeinsames Pixel. Der Hinweis über den Anzahlen unterscheidet diese Fälle anhand der Pixel vor der Rundung. Bei der Auswertung einer Serie geht nur der zweite Fall mit einem Wert von null in die Überlappung beidseits markierter Bereiche ein.

## Übereinstimmung zweier unabhängiger Befunder messen

Legen Sie Fälle und Anweisungen vorab fest. Beide Personen beurteilen dieselben Bilder, ohne die Masken der anderen Person zu sehen. Halten Sie Erfahrung, Hilfsmittel und das Verfahren zur Klärung von Abweichungen fest. Bewahren Sie beide Originale auf. Erstellen Sie die Datei `readings.json` in einem geschützten Ordner außerhalb des Repositorys mit einem Eintrag pro geplantem Fall. Verwenden Sie für alle Untersuchungen einer Person dasselbe Pseudonym. Setzen Sie `independent` nur bei unabhängigen Befundungen auf `true`.

```json
{"readers":{"a":"R1","b":"R2"},"independent":true,"cases":[{"patient":"P1","image":"image.png","a":"a.png","b":"b.png"}]}
```

Starten Sie die Befehle im Stammverzeichnis des Repositorys. Ersetzen Sie `/private/study` durch den geschützten Ordner. Pfade zu Bildern und Masken beziehen sich auf den Ordner der Manifestdatei. Wählen Sie einen neuen Dateinamen, um einen früheren Bericht zu erhalten.

```sh
cd imaging
uv run --locked --no-dev python -m workshop_ml.reader_agreement "/private/study/readings.json" > "/private/study/agreement.json"
```

Verwenden Sie Masken mit Werten von 0/1 oder 0/255 im ursprünglichen Bildraster. Eine leere Maske bedeutet, dass die Person keine Zielstruktur erkannt hat. Geben Sie bei fehlender Befundung `null` an. Der Bericht zählt unvollständige Paare gesondert. Er vergleicht das Vorliegen der Zielstruktur für jedes vollständige Paar. In den mittleren Dice-Wert je Patient gehen nur Fälle ein, bei denen beide Personen einen Bereich markiert haben. Für die Nachprüfung in der Reihenfolge des Manifests ergänzen Sie `--by-case`. Behalten Sie die Dateien vor Ort. [Methode und Grenzen auf Französisch](../plans/validation-scientifique.fr.md#accord-entre-deux-lecteurs)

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

Die Pixel eines Strichs bleiben erhalten, wenn Sie das Werkzeug wechseln oder einen späteren Strich rückgängig machen. Pinsel und Radierer können Pixel am Rand nur teilweise abdecken. Der Editor zeichnet den ersten Punkt und die folgenden Teilstrecken in derselben Reihenfolge erneut, um diese Abdeckung wiederherzustellen. [W3C, Zusammensetzen von Pixeln](https://www.w3.org/TR/compositing-1/#porterduffcompositingoperators)

- **Pinsel oder zusammenhängender Bereich?** Bei unregelmäßigen Rändern oder benachbartem Gewebe ähnlicher Helligkeit eignet sich der Pinsel. Die Bereichsauswahl vergleicht die Pixelhelligkeit mit der des Startpunkts und folgt den Nachbarpixeln oben, unten, links und rechts. Die gefundene Kontur hängt von Startpunkt, Helligkeitswerten des Quellbildes und Toleranz ab. Prüfen Sie sie, bevor Sie die Maske für das Training verwenden.
- **Maus oder Touchscreen.** Wählen Sie **Ein Objekt durch Klicken oder Tippen auf zwei Ecken einrahmen**. Klicken oder tippen Sie zuerst auf eine Ecke und dann auf die gegenüberliegende. Um nach der ersten Ecke neu zu beginnen, brechen Sie den Rahmen ab oder drücken Sie Escape.
- **Tastatur** — wechseln Sie mit Tab zum Bild, gehen Sie mit den Pfeiltasten je einen Pixel weiter und malen, löschen oder wählen Sie den Startpunkt mit der Leertaste. Für einen Rahmen markieren Sie beide gegenüberliegenden Ecken mit der Leertaste.
- **Zählformat** — jede YOLO-Zeile enthält `class x_center y_center width height` mit auf die Bildgröße normierten Koordinaten. Alle Rahmen verwenden Klasse `0`. Eine leere Datei bezeichnet null annotierte Objekte. Führen Sie diese Klasse im Datensatz auf und trennen Sie Bilder, Masken und Rahmen in eigene Ordner. [Trainingsdaten vorbereiten](federation.md) · [Ergebnis prüfen](model-validation.md)

## Zählannotation fortsetzen

Öffnen Sie dasselbe PNG und wählen Sie unter **YOLO-Zählrahmen öffnen** die zugehörige Textdatei (höchstens 8 MiB). Jede gültige Zeile ergibt einen Rahmen im aktuellen Bild. Prüfen Sie Bild und Dateinamen gemeinsam, da die Textdatei keine Bildkennung enthält. Der Import ersetzt alle Rahmen in einem rückgängig machbaren Schritt und erhält die Maske. Eine leere Datei entfernt die Rahmen. Bei einer ungültigen Zeile zeigt der Editor deren Nummer an und behält die bisherigen Rahmen.

Die Koordinaten folgen dem Ultralytics-Detektionsformat. Der Editor unterstützt die einzelne Zählklasse `0` und erhält beim erneuten Export die eingelesenen normierten Koordinaten. [Ultralytics-Datenformat für Objekterkennung](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

## Einen einzelnen Zählrahmen korrigieren

Geben Sie die Nummer des Rahmens in der Exportreihenfolge ein, beginnend bei 1. Der ausgewählte Rahmen erscheint mit einer schwarz-weiß gestrichelten Kontur über den überlappenden Rahmen. Mit **Ausgewählten Rahmen entfernen** löschen Sie diese Zeile. Machen Sie die letzte Änderung rückgängig, um den Rahmen an seiner ursprünglichen Position wiederherzustellen. Die übrigen Rahmen behalten ihre Koordinaten und ihre Reihenfolge. Die Maske wird separat bearbeitet. Auch in der Seitenleiste von CVAT können einzelne Objekte entfernt werden. [Objektseitenleiste in CVAT](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)
