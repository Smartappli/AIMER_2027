<a id="research-model-release-and-practical-exercises"></a>

# Veröffentlichung von Forschungsmodellen und praktische Übungen

[English](../model-validation.md) · [Français](../fr/model-validation.md) · [Nederlands](../nl/model-validation.md) · **Deutsch**

Öffnen Sie **Practice Workshop** aus dem authentifizierten Institution Header. Jedes Institutsmitglied kann einen synthetischen Detektorschwellenwert ändern, verpasste Objekte zählen, ein Modell auf Alpha, Beta und Gamma beurteilen und Longitudinalzählfehler vergleichen. Die Übungen verwenden den Sitzungsfortschritt und schaffen keine Trainingsjobs. Die Sprachauswahl deckt Englisch, Französisch, Niederländisch und Deutsch ab.

**Validierungshistorie** im Imaging-Workshop zeigt die Bewertungen eines Modellbesitzers, Quarantänegründe und JSON-LD Karten. Eine Änderung des Modellprofils, des Krankenhauses, des Geräts oder der Politik führt zu einer anderen Vergleichsreihe. Der Zähl-Benchmark misst separat einen angehefteten synthetischen Datensatz, Checkpoint und Protokoll in CI, mit gespeicherten historischen Metriken und Ausführungszeiten. [Benchmark-Zählung](benchmark.md)

<a id="four-release-controls"></a>

## Vier Freigabekontrollen

| Kontrolle | Nachweise und Folgen |
| --- | --- |
| Herkunft der Ausbildung | Vergleichen Sie den beobachteten image/annotation Fingerabdruck, die wahre Probenzahl und das Klassenhistogramm mit dem überprüften Manifest des lokalen Stewards. Überprüfen Sie zwei unterschiedliche Rezensentenidentitäten und erkennen Sie Verschiebungen gegenüber dem vorherigen Histogramm. Eine Drift-Waiver ist an den genau genehmigten Fingerabdruck gebunden. |
| Aktualisieren Sie Integrität und Einfluss | Erfordern Sie kompatible endliche Tensoren, vergleichen Sie das relative L2-Update mit einer vertrauenswürdigen Baseline und begrenzen Sie das effektive Durchschnittsgewicht jedes Instituts auf die Hälfte. Native Flower Updates sind an ein eingeschriebenes Krankenhaus und eine einzigartige runde Herausforderung gebunden. |
| Unabhängige Leistung | Jedes Krankenhaus bewertet den gefrorenen Kandidaten und seine Referenz auf einem separat eingeschriebenen Holdout. Überprüfen Sie die Überlappung mit lokalen Trainingspatienten oder Bild-Hashes. Measure Dice für die Segmentierung oder Matched Recall and Count MAE zur Erkennung, aufgeteilt nach Gerät. |
| Aggregate Rekonstruktion und Zuordnung | Rekonstruieren Sie das Aggregat aus genehmigten Beiträgen und Stichprobenzählungen. Vergleichen Sie Tensorwerte, gespeicherte Puffer und Modellmetadaten. Bewerten Sie auf einem verdächtigen Drei-Krankenhaus-Aggregat Alternativen, wobei jeder Beitrag ausgelassen wird. Fehlende Diagnosen geben den Checkpoint nicht frei. |

Jeder Bewerter akzeptiert Überprüfungsanfragen mit seinem eigenen Anmeldenachweis. Schulungsmitarbeiter können ihre eigenen Uploads nicht bewerben. Der Release-Service friert den Versuch ein, sammelt alle drei Berichte und meldet die Entscheidung an das Portal. Ein ausstehendes oder unter Quarantäne gestelltes Modell kann eine Studie nicht voranbringen oder als freigegebenes Artefakt heruntergeladen werden. Jede Quarantäne wird vor der Veröffentlichung im lokalen SQLite Journal persistiert und zum MLflow Experiment wiederholt `aimer/model-quality`. Führen Sie das Compose-Trackingprofil aus oder legen Sie MLFLOW_TRACKING_URI auf einen autorisierten Server ein. Behalten Sie das Volumen der Qualitätskontrolle und überwachen Sie die ausstehende Warteschlange. Ein Service-Ausfall lässt die Freigabe anhängig, bis der Mietvertrag wieder in Anspruch genommen werden kann.

<a id="poisoning-detection-tests"></a>

## Tests zum Nachweis von Vergiftungen

Alpha, Beta und Gamma geben jeweils einen Pass, ein Veto oder keinen Bericht zurück. Der Portal-Integrationstest übermittelt alle 27 Kombinationen durch das Release API. Eine Kombination gibt den Checkpoint frei. Sieben komplette Kombinationen stellen es in Quarantäne. Die 19 Kombinationen mit einem fehlenden Bericht lassen die Veröffentlichung anhängig. Eine Entscheidung, die als genehmigt gekennzeichnet ist, muss mit den Standortberichten übereinstimmen. [Release API Tests](../../website/test_release.py)

| Was die Tests variieren | Was sie überprüfen |
| --- | --- |
| Anmerkungen zur Ausbildung und Herkunft | Eine überarbeitete Maske mit identischer Klassenanzahl erfordert eine neue Überprüfung in jedem Krankenhaus. Die Tests üben wiederholte Rezensenten, die Klasse-Drift-Schwelle und einen Verzicht auf ein bestimmtes Inventar gebunden. |
| Eingereichte Tensoren und Beitragsgewichte | Ungültige Tensoren, Sample Counts, Site Identitys und runde Signaturen blockieren die Promotion. Zwei-Standort- und Drei-Standort-Beispiele überprüfen die effektive Kappe auf das Gewicht eines Krankenhauses gegen den tatsächlichen gemittelten Tensor. |
| Unabhängige Holdouts | Ein gemeinsames Bild oder Patient, eine geänderte Referenzmaske und ein leerer Holdout führen zu deutlichen Überprüfungsfehlern. Segmentierungsläufe üben die genauen Dice- und Updateschwellen aus. Ein echter Ultralytics Detektor und eine ungeübte Kontrollübung erinnern sich an synthetische Felder MAE. |
| Gesamtumstrukturierung | Ein veränderter gefrorener ganzzahliger Puffer wird auch bei identischen trainierbaren Gewichten detektiert. Doppelte oder fehlende Mitwirkende und nicht verifizierte Zählungen werden abgedeckt. Wenn eine Leave-one-Krankenhaus-out-Diagnose fehlschlägt, gilt immer noch die ursprüngliche Quarantäne. |
| Ausfälle und Einziehungen | Ein nicht verfügbarer Bewerter, unvollständige Gerätewerte, eine geänderte Richtlinie oder unbrauchbare numerische Beweise lassen die Lieferung ausstehen. Flower behält das letzte genehmigte In-Memory- und On-Disk-Modell bei. Die Alarmjournal-Tests umfassen Ausfälle MLflow, Wiederholungen und Deduplizierungen. |
| Verteilung in jedem Studienmodus | Individuelles Training isoliert die abgelehnte Version, sukzessives Training stoppt beim abgelehnten Vorgänger und föderierte Mittelungsblöcke herunterladen und die nächste Runde in allen drei Krankenhäusern. |

Führen Sie die Bildgebungsszenarien von `imaging/` mit `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py` aus. Von der Repository-Root laufen `uv run --locked python manage.py test website.test_release website.test_studies` die Portalfälle gegen PostgreSQL. Die Armaturen verwenden synthetische Bilder und registrierte Forschungsschwellen. Eine standortspezifische Validierungsstudie ist erforderlich, um die Sensitivität und falsch-positive Raten von Krankenhausdaten abzuschätzen [Bildgebende Szenarien](../../imaging/tests/test_poisoning_detection.py) · [Native Round und MLflow Tests](../../imaging/tests/test_model_review.py) · [Prüfung im Studienmodus](../../website/test_studies.py).

<a id="enroll-a-policy"></a>

## Registrieren Sie eine Politik

Mounten Sie das private Review-Verzeichnis jeder Site separat von den Trainingsdaten. Zum Beispiel verwendet eine Gegenstudie `review/alpha/v1/count/policy.json` mit entsprechenden Ordnern für Beta und Gamma. Segmentierungsprofile verwenden `<decoder>-<encoder>`. An jedem Überprüfungshalter und auf dem zentralen Referenzhalter für die Zähleraggregation wird eine schreibgeschützte lokale vertrauenswürdige Detektorvorlage als `count.pt` eingefügt. Für natives Flower registrieren Sie sich `review/reference/segmentation.safetensors` als vertrauenswürdiges Erstmodell. Bereitstellung einzigartiger Token aus dem Umweltbeispiel. Verwenden Sie TLS und unterschiedliche Betreiberidentitäten für separate Institute.

Die Politik hat diese erforderlichen Bereiche. Stellen Sie es vor dem Einreichen eines Trainingsjobs bereit und halten Sie die Richtlinien und Holdouts außerhalb der Schreibberechtigungen des Trainers.

| Feld | Inhalt |
| --- | --- |
| Baseline baseline_sha256 | Relativer Referenz-Checkpoint-Pfad und SHA-256 vom lokalen Forschungssteward verifiziert. |
| Datensätze | Mapping-Tastaturen durch den registrierten lokalen Datensatz Slug, oder `uploads` oder `federation` für die entsprechenden Aufgaben. Jeder Eintrag enthält Version, Fingerabdruck, Proben class_counts, previous_class_counts, Rezensenten, Patienten und image_hashes. Eine explizit akzeptierte Klassenverschiebung kann reviewed_drift gleich dem genehmigten Fingerabdruck enthalten. |
| Standby | Aufzeichnungen mit pseudonymen Patienten- und Gerätealiasen, Bild und image_sha256. Segmentierung fügt Maske und mask_sha256 hinzu. Detection fügt Ebenen mit Arrays von Klassenindexen und Pixel-Space-Boxen hinzu [class,x0,y0,x1,y1]. |
| Grenzen | Nicht negative Grenzen für class_shift, relative_update und die zulässigen Leistungsänderungen (Würfel für Segmentierung, Rückruf und Mae für Zählung). Das Studienteam muss diese Werte validieren und angemessene Holdout-Größen festlegen. |
| count_options | Fakultative feste Zählparameter, einschließlich Konfidenz, Kachel overlap_px und iou. Notieren Sie diese mit dem genehmigten Protokoll. |
| `corroboration` | Optionale Warnschwelle für eine Kennzahl auf den zurückgehaltenen Validierungsdaten. Bei `limits.dice` von 0,055 meldet etwa `{"dice": 0.0275}` einen Rückgang des Dice-Werts um mehr als 0,0275. |

Melden zwei verschiedene Kliniken bei demselben Kandidaten eine Verschlechterung derselben Kennzahl, kommt das Modell in Quarantäne. Mehrere Scanner einer Klinik zählen als eine Stimme. Schon eine Klinik kann die Freigabe mit einer Überschreitung ihres harten Grenzwerts stoppen. Lassen Sie die Schwellen vor dem Training an jedem Standort im Studienprotokoll genehmigen. Das synthetische Profil erhöht auch die Grenzen für Klassenhäufigkeit und Norm der Modellaktualisierung. Eine Änderung, die nur einen alten Grenzwert überschreitet, kann dadurch unentdeckt bleiben. Prüfen Sie die Schwellen an unabhängig beurteilten lokalen Fällen.

Bei drei unabhängigen Kliniken erlaubt das Konkordanzprofil zwei Warnschwellen für dieselbe Kennzahl. Bei einer harten Dice-Grenze von 0,06 sperrt `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` das Modell, wenn zwei Kliniken jeweils mehr als 0,04 oder alle drei jeweils mehr als 0,02 verlieren. Ein Rückgang um mehr als 0,06 an einer einzigen Klinik sperrt das Modell weiterhin.

Verwenden Sie die gleiche kanonische Trainingsinventar-Implementierung wie der Trainer in `workshop_ml.quality_data`. Überprüfen Sie die tatsächliche Bevölkerung, Etiketten und Datenrechte unabhängig. Digests binden das überprüfte Inventar an die Bytes, die vom Training gesehen werden. Die Raucharmaturen veranschaulichen eine vollständige synthetische Einschreibung für beide Modelltypen. Holdouts, Identitäten und Rohbilder verbleiben bei der bewertenden Institution.

Vor dem Laden wird die SHA-256 von jedem vertrauenswürdigen Ultralytics Template genehmigt. Geben Sie den verifizierten Digest in COUNT_WEIGHTS_SHA256 oder eine Read-Only-Datei mit dem Namen `count.pt.sha256` neben `count.pt` ein. Der Loader überprüft eine Privatkopie, bevor er sie an Ultralytics weiterleitet. Nur der Modellverwahrer des Instituts kann den zugelassenen Verdauungsprozess ändern. Föderierter Teilnehmeraustausch safetensors.

<a id="investigate-a-change-in-category-labels"></a>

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

## Untersuchen Sie eine Änderung der Kategorie-Etiketten

Der Drei-Krankenhaus-Benchmark berichtet falsch positiv auf gutartige Fall-Mix-Änderungen und Empfindlichkeit gegenüber Kategorie Häufigkeit und Codierung Vorfälle. Eine Prävalenzänderung kann echt sein. Wenn Rezensenten einen Codierfehler mit einer unabhängig genehmigten Etikettenzuordnung bestätigen, korrigieren Sie die Quelle in einer neuen Dataset-Version, trainieren Sie vom letzten genehmigten Checkpoint ab und wiederholen Sie die Drei-Site-Überprüfung. Ungelöste Etikettenmehrdeutigkeit bleibt in Quarantäne. [Messprotokoll und Baseline](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Erklären Sie einen Fall lokal

In der bildgebenden Umgebung, laufen `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0`. Verwenden Sie ein überprüftes binäres Segmentierungsmodell und ausgerichtetes Bild und Maske. Der Befehl schreibt eine Vordergrund-Wahrscheinlichkeitskarte, eine signierte Okklusionssensibilitätskarte und JSON mit Eingabefensterkoordinaten, Checkpoint-Digest und Messwerten. Es misst die Änderung der mittleren Vordergrundwahrscheinlichkeit innerhalb des kommentierten Bereichs, wenn jede Gitterzelle durch den Pro-Kanal-Mittelwert ersetzt wird. Rot bezeichnet eine Wahrscheinlichkeitsabnahme und Blau einen Anstieg. Die Werte hängen von der ROI, Störung und Vorverarbeitung ab. Untersuchen Sie Akquisitionsartefakte und validieren Sie sie mit Domain-Experten. Eine Heatmap stellt keine kausale oder diagnostische Beziehung her.

Zur Erkennung werden im privaten Zählen JSON die Klasse, das Konfidenz- und Begrenzungsfeld jeder Instanz in Quellebenenpixel aufgezeichnet. Inspizieren Sie das kommentierte Feld neben den vorgeschlagenen Erkennungen und überprüfen Sie falsch positive und verpasste Objekte. Bewahren Sie Bilder auf Fallebene, Karten und exportierte Berichte in der genehmigten Umgebung des Instituts auf.

Für die Klassifizierung als Ganzes akzeptiert der synthetische timm Referenzwert `--explain-case N` für ein Feld mit einer Nummerierung 0–17. Es zeichnet die ursprünglich vorhergesagte Klasse, Wahrscheinlichkeit, Referenzklasse und den Bewertungsfingerabdruck auf. Jede Okklusionszelle misst die Änderung der Wahrscheinlichkeit für dieselbe ursprüngliche Klasse, auch wenn eine andere Klasse zur neuen Vorhersage wird. Lesen Sie die signierte Karte zusammen mit dem ursprünglichen Feld und numerischen Werten. Diese Erklärung gilt derzeit für den Referenzwert-Klassifikator [Reproduzieren Sie die beiden Läufe](benchmark.md#compare-training-augmentation-and-explain-a-prediction).

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).
