<a id="research-model-release-and-practical-exercises"></a>

# Veröffentlichung von Forschungsmodellen und praktische Übungen

[English](../model-validation.md) · [Français](../fr/model-validation.md) · [Nederlands](../nl/model-validation.md) · **Deutsch**

Öffnen Sie nach der Anmeldung den **Übungsworkshop** in der Kopfzeile Ihrer Einrichtung. Alle Mitglieder können an synthetischen Daten die Konfidenzschwelle eines Detektors verändern, übersehene Objekte zählen, ein Modell an den Standorten Alpha, Beta und Gamma bewerten und Zählfehler im Zeitverlauf vergleichen. Der Fortschritt wird in der Sitzung gespeichert. Die Übungen starten keine Trainingsaufträge. Sie stehen auf Deutsch, Englisch, Französisch und Niederländisch zur Verfügung.

Wählen Sie in der ersten Übung 50 % und aktualisieren Sie die Erkennungen. Welche Symbole sind umrahmt? Öffnen Sie **Präzision und Sensitivität vergleichen** und wiederholen Sie den Versuch mit 60 %. Welcher Treffer entfällt? Die Präzision gibt an, welcher Anteil der Treffer korrekt ist. Die Sensitivität zeigt, welcher Anteil der markierten Objekte erkannt wurde.

Treffen Sie in den beiden nächsten Übungen eine Entscheidung und prüfen Sie dann die Rechnung. Vergleichen Sie die Änderung je Krankenhaus mit dem gleich gewichteten Mittelwert. Überschreitet ein Standort den Grenzwert? Prüfen Sie beim Zählen zuerst das Protokoll und teilen Sie dann die Summe der absoluten Fehler durch die Bildanzahl. Ein anderes Protokoll erlaubt in dieser Übung keinen Schluss auf eine Verbesserung gegenüber A.

Im Workshop für Bildgebung finden Eigentümer unter **Validierungshistorie** die Bewertungen ihrer Modelle, Gründe für eine Quarantäne und JSON-LD-Modellkarten. Ändert sich Modellprofil, Klinik, Gerät oder Prüfrichtlinie, beginnt eine neue Vergleichsreihe. Der Zählbenchmark prüft in der CI einen festgelegten synthetischen Datensatz, Checkpoint und Ablauf und speichert Kennzahlen und Laufzeiten im Zeitverlauf. [Benchmark zur Objektzählung](benchmark.md)

Jede Messung verweist auf die JSON-LD-Karte des Laufs. **Kandidat minus Referenz** vergleicht zwei Messwerte derselben Prüfung. **Kandidat minus vorheriger Kandidat** verweist auf den vorangegangenen Lauf mit einem Kandidatenwert in derselben Reihe. Maßgeblich ist der Erstellungszeitpunkt des Auftrags. Bei gleichem Zeitpunkt entscheidet die Auftragskennung. Fehlende Messwerte erscheinen als nicht verfügbar. Bei fehlendem oder ungültigem Hash der Prüfrichtlinie wird ein Messwert aus dem zeitlichen Vergleich ausgeschlossen. Differenzen haben die ursprüngliche Maßeinheit. Ein Anstieg des Dice-Werts von 0,80 auf 0,85 beträgt beispielsweise 0,05.

Die JSON-LD-Karte zeigt die für den Auftrag gespeicherten Einstellungen. Für die lokale oder föderierte Segmentierung enthält sie Encoder, Decoder und die eingestellte Anzahl lokaler Epochen. Für das Detektortraining nennt sie die eingestellte Epochenzahl. Aggregation und Instanzzählung durch Inferenz sind als eigene Vorgänge ohne lokales Training gekennzeichnet. Bei aktiviertem MLflow-Tracking folgen das Feld `operation` und die Trainingsparameter derselben Unterscheidung. Wie viele der angeforderten Epochen abgeschlossen wurden, lässt sich anhand der Ausführungsdaten prüfen. CLAIM-Punkt 25 verlangt eine Beschreibung des Trainingsverfahrens und seiner Hyperparameter. [CLAIM 2024, Punkt 25](https://rsna.github.io/claim/item-25.html)

Für jeden Kandidaten zeigt die Validierungshistorie, welche Kliniken eine Warnung auf dem unabhängigen Validierungsdatensatz gemeldet haben, welche Kennzahl betroffen ist und wie viele Stimmen die Regel erfordert. Jede Klinik zählt pro Kennzahl und Regel einmal, auch wenn mehrere Geräte den Schwellenwert überschreiten. Zwei Stimmen reichen bei einer Regel mit drei erforderlichen Stimmen noch nicht aus. Ein gesonderter Grund aus einer einzigen Klinik kann die Freigabe ebenfalls verhindern. Die JSON-LD-Karte enthält die Ursachencodes jeder Klinik und übernimmt `holdout_warnings`, sofern der Bericht dieses Feld enthält. Fehlt es in einem älteren Bericht, lassen sich die einzelnen Stimmen daraus nicht rekonstruieren. Historie und Freigabeentscheidung verwenden dieselbe Zählfunktion, damit der Eigentümer die Entscheidung nachvollziehen kann. MEASURE 2.8 im AI RMF Playbook des NIST empfiehlt, Risiken hinsichtlich Transparenz und Rechenschaftspflicht zu dokumentieren. Die Stimmschwellen stammen aus der Freigaberichtlinie des Projekts. [NIST AI RMF Playbook, MEASURE 2.8](https://airc.nist.gov/airmf-resources/playbook/measure/)

Im Prüfverlauf kann der Eigentümer der Einrichtung nach Durchsicht der Standortberichte **Quarantäne übernehmen** wählen. Das Portal speichert das Konto und den Zeitpunkt der ersten Übernahme. Das Modell bleibt gesperrt. Prüfen Sie die Gründe und die Datenversion mit den betroffenen Einrichtungen, bevor Sie einen korrigierten Kandidaten erneut unabhängig prüfen lassen. Der Eintrag setzt die NIST-Empfehlung zur Dokumentation von Untersuchungsschritten um. [NIST SP 800-61 Rev. 3, RS.AN-06](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)

Jede Karte im Prüfverlauf zeigt, wann der Auftrag erstellt wurde und wann das Portal die erste Prüfentscheidung erfasst hat. In JSON-LD bezeichnet `dateCreated` auf der obersten Ebene die Erstellung des Auftrags. Das Prüfdokument in `subjectOf` hat ein eigenes `dateCreated`, weil Schema.org diese Eigenschaft dem Entstehungszeitpunkt eines Werks zuordnet. Bei erneuter Übermittlung desselben Berichts bleibt der erste Zeitpunkt erhalten. Bei älteren Berichten kennzeichnet das Portal den Zeitpunkt als unbekannt und lässt das Datum des Prüfdokuments im Export aus. Zu jeder angezeigten Uhrzeit wird die Zeitzone angegeben. [Schema.org, dateCreated](https://schema.org/dateCreated) · [Schema.org, DigitalDocument](https://schema.org/DigitalDocument)

<a id="four-release-controls"></a>

## Vier Freigabekontrollen

| Kontrolle | Nachweise und Folgen |
| --- | --- |
| Herkunft der Trainingsdaten | Fingerabdruck von Bildern und Annotationen, tatsächliche Fallzahl und Klassenverteilung mit dem lokal geprüften Manifest abgleichen. Zwei verschiedene Prüfende müssen erkennbar sein. Verschiebungen gegenüber der vorherigen Klassenverteilung werden geprüft. Eine Ausnahme gilt nur für den ausdrücklich freigegebenen Fingerabdruck. |
| Integrität und Einfluss der Modellaktualisierung | Kompatible Tensoren mit endlichen Werten verlangen, die relative L2-Änderung mit einer vertrauenswürdigen Referenz vergleichen und den effektiven Gewichtsanteil je Standort auf die Hälfte begrenzen. Native Flower-Aktualisierungen sind an eine registrierte Klinik und eine eindeutige Anforderung der jeweiligen Runde gebunden. |
| Unabhängige Leistungsprüfung | Jede Klinik bewertet Kandidat und Referenz auf einem separat registrierten, zurückgehaltenen Prüfdatensatz. Überschneidungen mit lokalen Trainingspatienten oder Bild-Hashes werden geprüft. Die Auswertung erfasst Dice für die Segmentierung beziehungsweise Recall nach Zuordnung und den mittleren absoluten Zählfehler für die Detektion, jeweils aufgeschlüsselt nach Gerät. |
| Rekonstruktion und Zuordnung des Aggregats | Aggregat aus freigegebenen Beiträgen und Fallzahlen rekonstruieren. Tensorwerte, gespeicherte Puffer und Modellmetadaten vergleichen. Ist das Aggregat dreier Kliniken auffällig, wird die Berechnung unter Weglassen jeweils eines Beitrags geprüft. Ohne die erforderlichen Prüfergebnisse bleibt die Freigabe gesperrt. |

Jede Prüfstelle authentifiziert sich mit eigenen Zugangsdaten. Trainings-Worker dürfen ihre eigenen Uploads nicht freigeben. Der Freigabedienst schreibt den Modellstand für den Versuch fest, sammelt alle drei Berichte und meldet das Ergebnis ans Portal. Solange die Entscheidung aussteht oder das Modell unter Quarantäne steht, sind die Fortsetzung der Studie und der Download als freigegebenes Modell gesperrt. Der Dienst speichert jede Quarantäne vor der Veröffentlichung im lokalen SQLite-Protokoll und wiederholt bei Bedarf die Übermittlung an das MLflow-Experiment `aimer/model-quality`. Verwenden Sie das Compose-Profil für Tracking oder setzen Sie `MLFLOW_TRACKING_URI` auf einen autorisierten Server. Bewahren Sie das Audit-Volume auf und überwachen Sie ausstehende Einträge. Nach einem Dienstausfall bleibt die Freigabe offen, bis der Auftrag erneut übernommen werden kann.

<a id="poisoning-detection-tests"></a>

## Tests zur Erkennung von Modellmanipulation

Die Prüfstellen Alpha, Beta und Gamma können jeweils zustimmen, ein Veto einlegen oder keinen Bericht abgeben. Der Integrationstest prüft alle 27 Kombinationen über die Freigabe-API. Bei drei Zustimmungen wird der Checkpoint freigegeben. In sieben vollständigen Kombinationen kommt er in Quarantäne. In den 19 Fällen mit fehlendem Bericht bleibt die Entscheidung offen. Ein als genehmigt gemeldetes Ergebnis muss mit den Standortberichten übereinstimmen. [Tests der Freigabe-API](../../website/test_release.py)

| Was die Tests variieren | Was sie überprüfen |
| --- | --- |
| Anmerkungen zur Ausbildung und Herkunft | Eine überarbeitete Maske mit identischer Klassenanzahl erfordert eine neue Überprüfung in jedem Krankenhaus. Die Tests üben wiederholte Rezensenten, die Klasse-Drift-Schwelle und einen Verzicht auf ein bestimmtes Inventar gebunden. |
| Eingereichte Tensoren und Beitragsgewichte | Ungültige Tensoren, Sample Counts, Site Identitys und runde Signaturen blockieren die Promotion. Zwei-Standort- und Drei-Standort-Beispiele überprüfen die effektive Kappe auf das Gewicht eines Krankenhauses gegen den tatsächlichen gemittelten Tensor. |
| Unabhängige Prüfdaten | Überschneidungen bei Bildern oder Patienten, eine geänderte Referenzmaske und ein leerer Prüfdatensatz führen zu unterscheidbaren Fehlern. Segmentierungsläufe prüfen die exakten Grenzen für Dice und Modellaktualisierung. Ein trainierter Ultralytics-Detektor und ein untrainiertes Kontrollmodell prüfen Recall und MAE auf synthetischen Bildfeldern. |
| Rekonstruktion des Aggregats | Die Prüfung erkennt auch einen veränderten festgeschriebenen Ganzzahlpuffer bei identischen trainierbaren Gewichten. Sie deckt doppelte oder fehlende Beiträge und unbestätigte Fallzahlen ab. Schlägt die Diagnose durch Weglassen jeweils einer Klinik fehl, bleibt die ursprüngliche Quarantäne wirksam. |
| Ausfälle und Einziehungen | Ein nicht verfügbarer Bewerter, unvollständige Gerätewerte, eine geänderte Richtlinie oder unbrauchbare numerische Beweise lassen die Lieferung ausstehen. Flower behält das letzte genehmigte In-Memory- und On-Disk-Modell bei. Die Alarmjournal-Tests umfassen Ausfälle MLflow, Wiederholungen und Deduplizierungen. |
| Verteilung je Studienmodus | Beim Einzeltraining bleibt die abgelehnte Version isoliert. Sequenzielles Training hält beim abgelehnten Vorgänger an. Bei föderierter Mittelung sind Download und Folgerunde an allen drei Kliniken gesperrt. |

Führen Sie die Bildgebungsszenarien von `imaging/` mit `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py` aus. Von der Repository-Root laufen `uv run --locked python manage.py test website.test_release website.test_studies` die Portalfälle gegen PostgreSQL. Die Armaturen verwenden synthetische Bilder und registrierte Forschungsschwellen. Eine standortspezifische Validierungsstudie ist erforderlich, um die Sensitivität und falsch-positive Raten von Krankenhausdaten abzuschätzen [Bildgebende Szenarien](../../imaging/tests/test_poisoning_detection.py) · [Native Round und MLflow Tests](../../imaging/tests/test_model_review.py) · [Prüfung im Studienmodus](../../website/test_studies.py).

<a id="enroll-a-policy"></a>

## Prüfrichtlinie registrieren

Binden Sie das private Prüfverzeichnis jedes Standorts getrennt von den Trainingsdaten ein. Für eine Zählstudie dient beispielsweise `review/alpha/v1/count/policy.json`, mit entsprechenden Verzeichnissen für Beta und Gamma. Für die Segmentierung lautet das Profil `<decoder>-<encoder>`. Binden Sie an jeder Prüfstelle und am zentralen Referenzpfad für die Aggregation von Zählmodellen eine vertrauenswürdige lokale Detektorvorlage als `count.pt` schreibgeschützt ein. Für natives Flower registrieren Sie `review/reference/segmentation.safetensors` als vertrauenswürdiges Ausgangsmodell. Vergeben Sie eigene Token entsprechend der Umgebungsvorlage und verwenden Sie TLS sowie getrennte Betreiberidentitäten je Einrichtung.

Die folgende Tabelle beschreibt die Felder der Richtlinie. Legen Sie die Richtlinie vor dem ersten Trainingsauftrag fest. Der Trainingsprozess darf weder die Richtlinie noch die zurückgehaltenen Prüfdaten ändern.

| Feld | Inhalt |
| --- | --- |
| `baseline`, `baseline_sha256` | Relativer Pfad zum Referenz-Checkpoint und die von der lokalen Studienverantwortung geprüfte SHA-256-Prüfsumme. |
| `datasets` | Zuordnung nach registrierter Kurzbezeichnung des lokalen Datensatzes beziehungsweise `uploads` oder `federation` für die entsprechenden Aufgaben. Jeder Eintrag enthält `version`, `fingerprint`, `samples`, `class_counts`, `previous_class_counts`, `reviewers`, `patients` und `image_hashes`. Bei ausdrücklich genehmigter Änderung der Klassenverteilung kann `reviewed_drift` den freigegebenen Fingerabdruck enthalten. |
| `holdout` | Einträge mit pseudonymisierten Kennungen für Patient und Gerät sowie `image` und `image_sha256`. Für die Segmentierung kommen `mask` und `mask_sha256` hinzu. Bei der Detektion enthält `planes` je Bildebene Listen mit Klassenindex und Rahmen in Pixelkoordinaten `[class,x0,y0,x1,y1]`. |
| `limits` | Nichtnegative Grenzen für `class_shift`, `relative_update` und zulässige Leistungsänderungen (`dice` für Segmentierung, `recall` und `mae` für Zählung). Das Studienteam muss die Werte validieren und eine ausreichende Größe des unabhängigen Prüfdatensatzes festlegen. |
| `count_options` | Optionale feste Parameter für die Objektzählung, darunter `confidence`, `tile`, `overlap_px` und `iou`. Dokumentieren Sie diese im freigegebenen Protokoll. |
| `corroboration` | Optionale Warnschwelle für eine Kennzahl auf den zurückgehaltenen Validierungsdaten. Bei `limits.dice` von 0,055 meldet etwa `{"dice": 0.0275}` einen Rückgang des Dice-Werts um mehr als 0,0275. |

Registrieren Sie jede Bilddatei genau einmal im Prüfdatensatz des Standorts. Die Prüfstelle verifiziert den hinterlegten SHA-256-Wert der Datei und prüft vor der Bewertung beider Modelle, ob er über alle Geräte des Datensatzes hinweg nur einmal vorkommt. Bei einer Wiederholung kommt der Kandidat mit dem Grund `duplicate_holdout_image` in Quarantäne. Dateiname, Patientenpseudonym und Bildprüfsumme bleiben am Standort. Mehrere verschiedene Aufnahmen eines Patienten, die Schichten eines Volumens und die erneute Verwendung des Datensatzes für spätere Modellvergleiche sind zulässig. Die Prüfung erfasst bytegleiche Kopien. Gröger und Kollegen erläutern, wie Duplikate einzelnen Beobachtungen in der Auswertung zusätzliches Gewicht geben können. [Gröger et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/a7ce9b6a4db012cdaac28dd48989a17d-Abstract-Datasets_and_Benchmarks_Track.html)

Melden zwei verschiedene Kliniken bei demselben Kandidaten eine Verschlechterung derselben Kennzahl, kommt das Modell in Quarantäne. Mehrere Scanner einer Klinik zählen als eine Stimme. Schon eine Klinik kann die Freigabe mit einer Überschreitung ihres harten Grenzwerts stoppen. Lassen Sie die Schwellen vor dem Training an jedem Standort im Studienprotokoll genehmigen. Das synthetische Profil erhöht auch die Grenzen für Klassenhäufigkeit und Norm der Modellaktualisierung. Eine Änderung, die nur einen alten Grenzwert überschreitet, kann dadurch unentdeckt bleiben. Prüfen Sie die Schwellen an unabhängig beurteilten lokalen Fällen.

Bei drei unabhängigen Kliniken erlaubt das Konkordanzprofil zwei Warnschwellen für dieselbe Kennzahl. Bei einer harten Dice-Grenze von 0,06 sperrt `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` das Modell, wenn zwei Kliniken jeweils mehr als 0,04 oder alle drei jeweils mehr als 0,02 verlieren. Ein Rückgang um mehr als 0,06 an einer einzigen Klinik sperrt das Modell weiterhin.

Verwenden Sie die gleiche kanonische Trainingsinventar-Implementierung wie der Trainer in `workshop_ml.quality_data`. Überprüfen Sie die tatsächliche Bevölkerung, Etiketten und Datenrechte unabhängig. Digests binden das überprüfte Inventar an die Bytes, die vom Training gesehen werden. Die Raucharmaturen veranschaulichen eine vollständige synthetische Einschreibung für beide Modelltypen. Holdouts, Identitäten und Rohbilder verbleiben bei der bewertenden Institution.

Lassen Sie vor dem Laden jeder vertrauenswürdigen Ultralytics-Vorlage deren SHA-256-Prüfsumme freigeben. Hinterlegen Sie den geprüften Wert in `COUNT_WEIGHTS_SHA256` oder in der schreibgeschützten Datei `count.pt.sha256` neben `count.pt`. Der Lader prüft eine private Kopie und übergibt sie anschließend an Ultralytics. Nur die für die Modellverwaltung zuständige Stelle darf den genehmigten Hashwert ändern. Föderierte Teilnehmer tauschen Modellgewichte im safetensors-Format aus.

<a id="investigate-a-change-in-category-labels"></a>

### Einen Checkpoint vor der Wiederverwendung prüfen

Für den übergeordneten Checkpoint und jeden Beitrag einer Studienrunde übermittelt das Portal den SHA-256-Wert aus der früheren Freigabe. Der Trainingsworker und der unabhängige Freigabedienst berechnen den Hash beim Herunterladen. Training, Aggregation oder Bewertung setzen eine nicht leere Datei voraus, die zum gespeicherten Hash passt. Bei einer Abweichung schlägt der Trainingsauftrag fehl oder die unabhängige Prüfung bleibt ausstehend. Ein Übertragungsfehler verhindert die Nutzung ebenfalls und behält seinen eigenen Fehlertyp im Dienstprotokoll.

Fehlt einer älteren Freigabe ein verwendbarer Hash, wählen Sie einen Checkpoint mit überprüfbarer Freigabe oder lassen Sie das Modell erneut prüfen. Aktualisieren Sie das Portal und beide Worker gemeinsam, damit die Zuweisung und ihre Empfänger den Abgleich unterstützen. Der Abgleich bindet die Datei an eine bestimmte freigegebene Version und setzt die Integrität der gespeicherten Freigabe voraus. SLSA beschreibt diesen Abgleich als einen Schritt der Herkunftsprüfung und nennt gesonderte Signatur- und Vertrauensprüfungen. [SLSA v1.2, Artefakte überprüfen, Schritt 1](https://slsa.dev/spec/v1.2/verifying-artifacts)

<a id="study-poisoning-profiles"></a>

### Schutzprofile für eine Studie hinterlegen

Vor der Freigabe des Ausgangsmodells trägt jede Klinik die unterstützten Profile in ihre eigene `policy.json` ein. Der beim Ausgangsmodell erfasste SHA-256-Wert bindet auch alle weiteren Runden und aggregierten Modelle an dieselbe Dateiversion. Um ein Profil nachträglich hinzuzufügen, registrieren Sie eine neue Richtlinienversion und lassen ein Ausgangsmodell unter dieser Version freigeben.

Dieser Ausschnitt zeigt beide Profile für eine synthetische Segmentierungsstudie mit `limits.dice` gleich 0,06. Bestimmen Sie die Schwellen anhand unabhängiger lokaler Validierungsdaten. Die harten Grenzwerte legt jede Klinik fest.

```json
{
  "poisoning_profiles": {
    "v2": {"dice": 0.03},
    "v3": {"dice": {"two_sites": 0.04, "three_sites": 0.02}}
  }
}
```

Für die Objektzählung braucht jedes Profil Regeln für `recall` und `mae`. V2 verwendet je Kennzahl eine Schwelle. V3 verwendet je Kennzahl `two_sites` und `three_sites`. Jede Warnschwelle muss positiv sein und unter dem zugehörigen harten Grenzwert liegen. Die Schwelle für drei Kliniken muss unter der Schwelle für zwei Kliniken liegen.

Ältere Studien behalten ihre ursprüngliche Richtlinie. Eine Klinik kann das gewählte Profil mit dem bisherigen Feld `corroboration` bestätigen, wenn die Regeln vollständig zum Profil und zu den Modellkennzahlen passen. Enthält die Datei `poisoning_profiles`, muss das gewählte Profil darin stehen. Ein fehlendes Profil, unvereinbare Regeln oder eine geänderte Prüfsumme verhindern die Freigabe.

## Änderungen an Klassenbezeichnungen untersuchen

Der Drei-Kliniken-Benchmark misst Fehlalarme bei harmlosen Änderungen der Fallzusammensetzung und die Erkennung von Vorfällen mit geänderten Klassenhäufigkeiten oder Kodierungen. Eine veränderte Prävalenz kann die tatsächliche Population widerspiegeln. Bestätigt die Prüfung anhand einer unabhängig genehmigten Klassenzuordnung einen Kodierfehler, korrigieren Sie die Quelle in einer neuen Datensatzversion. Trainieren Sie vom letzten freigegebenen Checkpoint aus erneut und wiederholen Sie die Prüfung an allen drei Standorten. Bleibt die Zuordnung unklar, bleibt das Modell in Quarantäne. [Messprotokoll und Referenz](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Einen Einzelfall lokal erklären

Führen Sie in der Bildgebungsumgebung `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0` mit einem geprüften binären Segmentierungsmodell und einem räumlich ausgerichteten Bild-Masken-Paar aus. Der Befehl erzeugt eine Karte der Vordergrundwahrscheinlichkeit, eine Okklusionskarte mit vorzeichenbehafteten Werten und eine JSON-Datei mit Bildfenster, Checkpoint-Prüfsumme und Messwerten. Standardmäßig ersetzt er nacheinander jede Rasterzelle durch den Mittelwert ihres Bildkanals und misst die Änderung der mittleren Vordergrundwahrscheinlichkeit im annotierten Bereich. Rot kennzeichnet einen Rückgang, Blau einen Anstieg. Die Werte hängen von Region, Störung und Vorverarbeitung ab. Prüfen Sie mögliche Aufnahmeeffekte mit Fachleuten. Eine Heatmap allein belegt weder Kausalität noch diagnostische Aussagekraft.

Die Standardeinstellungen sind `--grid 4 --baseline mean`. Zum Vergleich führen Sie den Befehl mit `--baseline zero` in einem anderen Ausgabeverzeichnis aus und behalten Raster und Annotation bei. Bei N Zellen je Achse werden eine ursprüngliche und N² veränderte Vorhersagen berechnet. In `explanation.json` enthält `fill_values` den Ersatzwert jedes Eingangskanals. Die Rechtecke schließen die linke und obere Kante ein und die rechte und untere Kante aus.

Für jedes erkannte Objekt enthält der private JSON-Zählbericht die Klasse, Konfidenz und den Begrenzungsrahmen in Pixelkoordinaten der ursprünglichen Bildebene. Vergleichen Sie die vorgeschlagenen Treffer mit dem annotierten Bildfeld und prüfen Sie Fehlalarme und übersehene Objekte. Bewahren Sie fallbezogene Bilder, Karten und exportierte Berichte in der genehmigten Umgebung Ihrer Einrichtung auf.

Für die Klassifizierung als Ganzes akzeptiert der synthetische timm Referenzwert `--explain-case N` für ein Feld mit einer Nummerierung 0–17. Es zeichnet die ursprünglich vorhergesagte Klasse, Wahrscheinlichkeit, Referenzklasse und den Bewertungsfingerabdruck auf. Jede Okklusionszelle misst die Änderung der Wahrscheinlichkeit für dieselbe ursprüngliche Klasse, auch wenn eine andere Klasse zur neuen Vorhersage wird. Lesen Sie die signierte Karte zusammen mit dem ursprünglichen Feld und numerischen Werten. Diese Erklärung gilt derzeit für den Referenzwert-Klassifikator [Reproduzieren Sie die beiden Läufe](benchmark.md#compare-training-augmentation-and-explain-a-prediction).

Die lokale Datei `roi.png` zeigt die für die Bewertung verwendete skalierte Maske. Weiße Pixel gehören zur Region. `roi.foreground_pixels` gibt deren Fläche in Pixeln an. `source_window` verortet die Kachel in der ursprünglichen Bildebene. Die Kartenrechtecke verwenden die Pixel der Modelleingabe. Für die Klassifikation stehen `--explain-grid` und `--explain-baseline` zur Verfügung. Beim Vergleich zweier Ersatzwerte müssen `input_tensor.sha256`, `model_state_sha256` und die Klasse `target` übereinstimmen. `evaluation_contrast` beschreibt die Transformation des Bildfelds. Bei der Segmentierung vergleichen Sie auch die Prüfsummen von Checkpoint und Maske.

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

## Zwei Reihen binärer Masken lokal vergleichen

Legen Sie unter `imaging/` eine Datei `pairs.json` mit einem Eintrag pro zurückgehaltenem Bild oder Volumen an. Verwenden Sie pro Person dasselbe lokale Pseudonym, eine Referenzmaske und zwei Vorhersagen im selben Raster mit den Werten 0/1 oder 0/255. Ersetzen Sie die Beispieldateien durch lokale Dateien.

```json
{"cases":[{"patient":"P1","image":"a.png","mask":"label.png","baseline":"first.png","candidate":"second.png"}]}
```

```sh
uv run --locked python -m workshop_ml.paired_masks pairs.json > comparison.json
```

Version 2 des Berichts behält die bisherigen Kennzahlen bei. Bei positiven Referenzen zählt `positive_case_transitions.counts` die Fälle nach Zeile des Ausgangsmodells und Spalte des Kandidaten. `empty` steht für eine leere Vorhersage, `disjoint` für eine Region vollständig außerhalb der Referenz und `overlap` für mindestens ein gemeinsames Pixel. `no_overlap_fraction_on_positive_cases` fasst die ersten beiden Zustände zusammen und mittelt die Anteile pro Patient. Ein niedrigerer Wert ist hier günstiger. Ein gemeinsames Pixel belegt keine ausreichende Maskenqualität. [Rechenbeispiel (Französisch)](../plans/decisions-atelier.fr.md)

Jede Person hat innerhalb einer Gruppe das gleiche Gewicht. Ein positiver Dice-Unterschied bei vorhandener Zielstruktur spricht für den Kandidaten. Steigt bei leeren Referenzmasken der Anteil der Fälle mit vorhergesagtem Vordergrund, schneidet das Ausgangsmodell besser ab. Fehlende Schätzungen erscheinen als `null`. Bei kleinen Stichproben kann das explorative gepaarte Bootstrap-Intervall unzuverlässig sein. Bewahren Sie den Bericht vor Ort auf. Die Freigabeentscheidung bleibt unverändert. [Methode und Grenzen (Französisch)](../plans/validation-scientifique.fr.md)
