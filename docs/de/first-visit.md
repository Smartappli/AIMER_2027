# Ihr erster Besuch in der Bildgebungswerkstatt

[English](../first-visit.md) · [Français](../fr/first-visit.md) · [Nederlands](../nl/first-visit.md) · **Deutsch**

Angenommen, Sie möchten Zellen auf einem Mikroskopbild zählen. In der integrierten Übung können Sie mit künstlichen Daten ausprobieren, wie der Schwellenwert das Ergebnis verändert. Dafür genügen ein Mitgliedskonto und ein Browser.

## 1. Den eigenen Arbeitsbereich finden

Drücken Sie in der Werkstatt und im Katalog die Tabulatortaste, um **Zum Hauptinhalt springen** anzuzeigen. Mit der Eingabetaste überspringen Sie die Kopfzeile. Der nächste Tabulatorschritt führt zu einem Bedienelement im Hauptinhalt. Das Sprachmenü zeigt jede Sprache unter ihrem eigenen Namen.

Öffnen Sie die Adresse aus Ihrer Einladung. Melden Sie sich an, wählen Sie Ihre Sprache und prüfen Sie oben den Namen der Einrichtung oder des Teams. Ein Arbeitsbereich (auch *Mandant* oder *Tenant*) bündelt Mitglieder, Berechtigungen und Aufträge. Ohne Konto zeigt der [bebilderte Rundgang](index.html) die Ansichten für Eigentümer und Mitglieder.

## 2. Die passende Aufgabe wählen

```mermaid
flowchart TD
    Q["Was möchten Sie wissen?"]
    Q --> S["Welche Pixel gehören zum Gewebe?"]
    S --> M["Segmentierung ergibt eine Maske"]
    Q --> C["Wie viele einzelne Zellen sind sichtbar?"]
    C --> N["Die Zählung liefert Positionen und eine Anzahl"]
    Q --> L["Zu welcher Gruppe gehört das ganze Bild?"]
    L --> K["Klassifikation vergibt eine Bezeichnung"]
```

Ein **Modell** ist ein Programm, das anhand von Beispielen trainiert wurde. Eine **Annotation** ist eine Markierung zu einem Beispiel, etwa ein Rahmen um eine Zelle. Eine **Maske** ist ein gleich großes Bild, dessen markierte Pixel eine Region abgrenzen. Das Portal unterstützt Segmentierung und Zählung. Die Klassifikation ganzer Bilder ist im Forschungsbenchmark verfügbar.

## 3. Eine Zählung ausprobieren

1. Öffnen Sie in der Kopfzeile Ihrer Einrichtung den Übungsbereich und wählen Sie die Zählübung. Notieren Sie die Referenzanzahl.
2. Ändern Sie die Konfidenzschwelle. Sie legt fest, wie sicher der Detektor sein muss, damit ein Treffer mitzählt. Welche Objekte fallen weg, wenn Sie den Wert erhöhen?
3. Zählen Sie übersehene Objekte und zusätzliche Treffer getrennt. Angenommen, es gibt **10** Referenzzellen und das System meldet **9** Objekte, darunter ein Staubkorn. Es hat **8** echte Zellen erkannt, **2** übersehen und **1** Objekt zu viel gezählt. Eine Gesamtzahl nahe zehn kann Fehler verdecken.

## 4. Den Katalog befragen und Belege prüfen

Fragen Sie beispielsweise „Ich möchte sich berührende Zellen auf zweidimensionalen Mikroskopbildern zählen. Meine Annotationen sind Rahmen. Welche Modelle wurden an vergleichbaren Bildern geprüft?“ Öffnen Sie eine zitierte Studie. Prüfen Sie, was gezählt wurde, wer die Bilder markiert hat und ob eine andere Einrichtung das Modell getestet hat. Ein leeres Feld in der Studienkarte zeigt offenen Prüfbedarf. Auf Wunsch liest eine virtuelle Figur die Antwort vor.

## Nächste Schritte

- **Forschung oder Analyse** — [Bild und Maske vorbereiten](workshop.md), [Studienbelege lesen](knowledge.md) oder [Ergebnisse im Zeitverlauf vergleichen](benchmark.md).
- **Verantwortliche für den Arbeitsbereich** — [Team und Warteschlange verwalten](workshop.md) und [eine Studie mit einem anderen Krankenhaus planen](federation.md).
- **Krankenhaus-IT** — [Dienst installieren](hospital-installation.md), [Architektur einsehen](architecture.md) und [verschlüsselte Aggregation einrichten](secure-aggregation.md).

[Ein Beispiel annotieren und einen Bereich segmentieren](image-annotation.md).
