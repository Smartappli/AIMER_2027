# Uw eerste bezoek aan het beeldvormingsatelier

[English](../first-visit.md) · [Français](../fr/first-visit.md) · **Nederlands** · [Deutsch](../de/first-visit.md)

Stel dat u cellen wilt tellen op een microscoopbeeld. Met een ledenaccount kunt u dit oefenen op fictieve gegevens in de ingebouwde oefening. Een browser volstaat. U kunt de installatie, de opdrachtregel en patiëntendossiers voorlopig overslaan.

## 1. Vind uw werkruimte

Open het adres uit uw uitnodiging. Meld u aan, kies uw taal en controleer bovenaan de naam van de instelling of het team. Een werkruimte (ook *tenant* genoemd) groepeert leden, rechten en taken. Hebt u nog geen account, bekijk dan in de [rondleiding met afbeeldingen](index.html) wat een eigenaar en een lid zien.

## 2. Kies wat u wilt meten

```mermaid
flowchart TD
    Q["Wat wilt u weten?"]
    Q --> S["Welke pixels horen bij het weefsel?"]
    S --> M["Segmentatie levert een masker op"]
    Q --> C["Hoeveel afzonderlijke cellen zijn zichtbaar?"]
    C --> N["De telling geeft posities en een aantal"]
    Q --> L["Tot welke groep behoort het hele beeld?"]
    L --> K["Classificatie kent één label toe"]
```

Een **model** is een programma dat leert uit voorbeelden. Een **annotatie** is een aanduiding bij een voorbeeld, zoals een kader rond een cel. Een **masker** is een even groot beeld waarin gemarkeerde pixels een gebied afbakenen. Het portaal biedt segmentatie en telling. Classificatie van hele beelden is beschikbaar in de onderzoekstest.

## 3. Probeer een telbeslissing

1. Open vanuit de balk van uw instelling de oefenomgeving en kies de teloefening. Noteer het referentieaantal.
2. Verander de betrouwbaarheidsdrempel, de minimale score om een detectie mee te tellen. Bekijk welke objecten verdwijnen wanneer u de drempel verhoogt.
3. Tel gemiste objecten en extra detecties afzonderlijk. Stel dat er **10** referentiecellen zijn en de detector **9** objecten vindt, waaronder één stukje vuil. Dan zijn **8** echte cellen gevonden, **2** gemist en **1** object te veel geteld. Een totaal dicht bij tien kan fouten verbergen.

## 4. Raadpleeg de catalogus en controleer de bronnen

Probeer “Ik wil elkaar rakende cellen tellen op 2D-microscoopbeelden. Mijn annotaties zijn kaders. Welke modellen zijn op vergelijkbare beelden geëvalueerd?” Open een aangehaalde studie. Controleer wat er is geteld, wie de beelden annoteerde en of een andere instelling het model heeft getest. Een leeg veld op de studiekaart vraagt om verdere controle. De presentator kan het antwoord voorlezen.

## Verder lezen

- **Onderzoek of analyse** — [bereid een beeld en een masker voor](workshop.md), [lees het wetenschappelijke bewijs](knowledge.md) of [vergelijk resultaten in de tijd](benchmark.md).
- **Eigenaar** — [beheer het team en de takenwachtrij](workshop.md) en [plan een studie met een ander ziekenhuis](federation.md).
- **ICT-team** — [installeer de dienst](hospital-installation.md), [bekijk de architectuur](architecture.md) en [configureer versleutelde aggregatie](secure-aggregation.md).

[Een voorbeeld annoteren en een gebied segmenteren](image-annotation.md).
