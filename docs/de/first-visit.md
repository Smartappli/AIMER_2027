# Ihr erster Besuch in der Bildgebungswerkstatt

[English](../first-visit.md) · [Français](../fr/first-visit.md) · [Nederlands](../nl/first-visit.md) · **Deutsch**

Stellen Sie sich vor, Sie möchten Zellen auf einem Mikroskopbild zählen. Mit einem Mitgliedskonto können Sie diese Entscheidungen in der integrierten Übung mit künstlichen Daten ausprobieren. Sie brauchen nur einen Browser. Installation, Befehlszeile und Patientenakten können Sie vorerst überspringen.

## 1. Den eigenen Arbeitsbereich finden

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
2. Ändern Sie den Schwellenwert. Das ist die Mindestbewertung, ab der ein Treffer gezählt wird. Sehen Sie nach, welche Objekte bei einem höheren Wert wegfallen.
3. Zählen Sie übersehene Objekte und zusätzliche Treffer getrennt. Angenommen, es gibt **10** Referenzzellen und das System meldet **9** Objekte, darunter ein Staubkorn. Es hat **8** echte Zellen erkannt, **2** übersehen und **1** Objekt zu viel gezählt. Eine Gesamtzahl nahe zehn kann Fehler verdecken.

## 4. Den Katalog befragen und Belege prüfen

Fragen Sie beispielsweise „Ich möchte sich berührende Zellen auf zweidimensionalen Mikroskopbildern zählen. Meine Annotationen sind Rahmen. Welche Modelle wurden an vergleichbaren Bildern geprüft?“ Öffnen Sie eine zitierte Studie. Prüfen Sie, was gezählt wurde, wer die Bilder markiert hat und ob eine andere Einrichtung das Modell getestet hat. Ein leeres Feld in der Studienkarte zeigt offenen Prüfbedarf. Auf Wunsch liest eine virtuelle Figur die Antwort vor.

## Nächste Schritte

- **Forschung oder Analyse** — [Bild und Maske vorbereiten](workshop.md), [Studienbelege lesen](knowledge.md) oder [Ergebnisse im Zeitverlauf vergleichen](benchmark.md).
- **Verantwortliche für den Arbeitsbereich** — [Team und Warteschlange verwalten](workshop.md) und [eine Studie mit einem anderen Krankenhaus planen](federation.md).
- **Krankenhaus-IT** — [Dienst installieren](hospital-installation.md), [Architektur einsehen](architecture.md) und [verschlüsselte Aggregation einrichten](secure-aggregation.md).

[Ein Beispiel annotieren und einen Bereich segmentieren](image-annotation.md).
