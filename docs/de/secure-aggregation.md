# Wie drei Kliniken ein gemeinsames Modell entschlüsseln

[English](../secure-aggregation.md) · [Français](../fr/secure-aggregation.md) · [Nederlands](../nl/secure-aggregation.md) · **Deutsch**

Angenommen, Alpha, Beta und Gamma möchten voneinander lernen. Jede Klinik trainiert vor Ort eine Kopie desselben Ausgangsmodells. Ein Modell besteht aus Zahlen, den Gewichten. Die Koordination kann verschlüsselte Gewichte addieren und mit öffentlichen Fallzahlen multiplizieren. Alle drei befugten Prüfer müssen der Entschlüsselung zustimmen. Bei gleicher Fallzahl und Einzelwerten von 2, 4 und 6 ergibt sich das gemeinsame Gewicht 4.

```mermaid
sequenceDiagram
    participant H as Kliniktrainer
    participant E as Drei unabhängige Prüfer
    participant C as Koordination
    H->>E: Modell jeder Klinik über privaten Kanal
    E->>E: Herkunft, Einfluss und lokale Leistung prüfen
    E->>C: Signierte Prüfsummen und verschlüsselte Beiträge
    E->>E: Alle drei bestätigen und entschlüsseln dieselbe Summe intern
    E->>E: Jedes Gewicht vergleichen und das neue Modell prüfen
    E->>C: Freigabe nach drei übereinstimmenden Signaturen
```

## Einen Studienmodus wählen

Verwenden Sie **Föderiertes Training** für die native Flower-Segmentierung mit dem ResNet-18-Encoder von timm und dem U-Net-Decoder von SMP. Studien mit eigener angepasster Kopie oder Weitergabe an die nächste Klinik teilen ausdrücklich ein freigegebenes Ausgangsmodell. Bei der herkömmlichen Mittelung im Portal erhält der organisierende Worker einzelne Modelle. Auf externen Domains ist die verschlüsselte Mittelung standardmäßig vorgeschrieben. Lokal erzwingt `FEDERATION_REQUIRE_FHE=1` dieselbe Einschränkung.

**Wer sieht was?** Trainingsbilder und Validierungsfälle bleiben in ihrer Klinik. Befugte unabhängige Prüfer können alle drei Einzelmodelle im Klartext auf Manipulation untersuchen. Die Koordination erhält verschlüsselte Beiträge, Fallzahlen, signierte Prüfsummen, Bewertungsmetriken des Gesamtmodells und das freigegebene Modell. Wer zwei Eingaben und die genaue Summe kennt, kann die dritte ableiten. Regeln Sie Teilnahme, Zugriffe, Aufbewahrung und das Risiko einer Absprache.

## Einrichtung durch die IT

1. Verwenden Sie das Image des Bildgebungsdienstes mit `aimer-fhe`. Zum lokalen Bauen verwenden Sie Go 1.27.5 im Ordner `imaging/secureagg` mit folgenden Befehlen. Geben Sie bei Bedarf den absoluten Programmpfad in `AIMER_FHE_BIN` an. Jede Klinik erstellt einmal ihre eigene Signaturidentität auf ihrem Prüfrechner. Schützen Sie das private Verzeichnis und bestätigen Sie öffentliche Schlüssel und Richtlinienprüfsummen über einen unabhängigen Kanal.

```sh
go test -mod=readonly ./...
go build -mod=readonly -o /opt/aimer/bin/aimer-fhe .
```

2. Erzeugen Sie die Standortidentität in der Python-Umgebung des Bildgebungsdienstes. Sammeln Sie auf dem Registrierungsrechner die drei **öffentlichen** Schlüssel und freigegebenen Richtlinien. Erstellen Sie ein Teilnehmerverzeichnis und verteilen Sie identische vertrauenswürdige, schreibgeschützte Kopien an Standorte, Koordination und Freigabedienst. Ersetzen Sie die Beispielpfade durch die Ihrer Studie.

```sh
python -m workshop_ml.secure_round identity /private/authority
python -m workshop_ml.secure_round enroll /trusted/roster.json --study segmentation-pilot \
  --baseline /trusted/seed.safetensors --policy v1 --rounds 2 \
  --hospital alpha /trusted/alpha.pub /trusted/alpha-policy.json \
  --hospital beta /trusted/beta.pub /trusted/beta-policy.json \
  --hospital gamma /trusted/gamma.pub /trusted/gamma-policy.json
```

| Einstellung | Empfänger und Zweck |
| --- | --- |
| `FHE_ROSTER`, `FHE_PUBLIC_EXCHANGE` | Alle vier Rollen. Der Studienbereich enthält signierte Nachrichten, verschlüsselte Beiträge und freigegebene Mittelwerte. |
| `FLOWER_BASELINE` | Koordination, Trainer und Prüfer. Dieselbe verifizierte safetensors-Ausgangsdatei verwenden. |
| `FHE_SITE_INBOX` | Nur Trainer und Prüfer einer Klinik. Enthält das zu prüfende Modell. |
| `FHE_REVIEW_EXCHANGE` | Nur die drei befugten Prüfer. Enthält Einzelmodelle im Klartext, Entschlüsselungsanteile und den vorgeschlagenen Mittelwert. |
| `FHE_SITE_STATE`, `REVIEW_SITE`, `REVIEW_ROOT`, `QUALITY_AUDIT_DB` | Pro Prüfer privater Signaturschlüssel und Rundenregister, registrierter Standortname, schreibgeschützte Validierungsdaten und dauerhaftes Alarmjournal. `MLFLOW_TRACKING_URI` legt das MLflow-Ziel fest. |

3. Trennen Sie diese Ordner durch eigene Mounts, Zugriffsidentitäten, verschlüsselte Speicherung und authentifizierten Transport. Das Zieldateisystem muss atomare Veröffentlichung über Hardlinks unterstützen. Die Koordination darf weder auf den Prüferaustausch noch auf lokale Postfächer oder Schlüsselordner zugreifen. Konfigurieren Sie `FLOWER_STUDY`, `FLOWER_ROUNDS`, `HOSPITAL_HOST` der Worker, TLS und Datensatz laut Föderationsleitfaden. Starten Sie je Klinik einen Prüfer und die Koordination. Alle Eigentümer starten dieselbe Studie.

```sh
python -m workshop_ml.secure_round peer
```

## Fehler, Wiederanlauf und Sicherheitsgrenzen

Jede Klinik kann die Freigabe stoppen. Eine fehlende Teilnahme, geänderte Richtlinie, widersprüchliche Signatur oder unerwartete Summe sperrt die Veröffentlichung. Prüfen Sie das lokale Journal und das MLflow-Experiment `aimer/model-quality`. Bewahren Sie nach einem Fehler die Nachweise auf, beheben Sie die Ursache und registrieren Sie eine neue Sitzung mit frischem Zufallswert. Löschen Sie niemals die Rundenmarkierung, um eine zweite Entschlüsselung zu erzwingen. Jede Runde erhält frische Schlüsselanteile.

Das BGV-Verfahren in Lattigo verarbeitet begrenzte Festkommazahlen (Betrag höchstens 32, Skalierung 2²⁰) mit verschlüsselter Addition und Multiplikation mit öffentlichen ganzen Zahlen. Jeder Standort liefert 1 bis 1.000.000 freigegebene Beispiele und höchstens die Hälfte des effektiven Gewichts. Das lokale Gradiententraining erfolgt in der Klinik im Klartext. ML-DSA-65 signiert die Nachrichten. BGV beruht auf mathematischen Gitterannahmen. Die Funktionstests verwenden synthetische Daten. Für den Klinikbetrieb sind unabhängige kryptografische Begutachtung, Zugriffstests vor Ort und klinische Validierung erforderlich.

[Federation](federation.md) · [Lattigo security model](https://github.com/tuneinsight/lattigo/blob/v6.2.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
