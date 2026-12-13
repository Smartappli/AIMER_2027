# Uw eerste bezoek aan het beeldvormingsatelier

[English](../first-visit.md) · [Français](../fr/first-visit.md) · **Nederlands** · [Deutsch](../de/first-visit.md)

Wilt u cellen leren tellen op een microscoopbeeld? Met een ledenaccount kunt u dit in de browser oefenen op fictieve gegevens. Voor deze eerste oefening hebt u alleen toegang tot het portaal nodig.

## 1. Vind uw werkruimte

Druk in het atelier en de catalogus op Tab om **Naar de hoofdinhoud** te tonen. Druk op Enter om de kop over te slaan. Met de volgende Tab bereikt u een bedieningselement in de hoofdinhoud. Elke taal staat onder haar eigen naam in het taalmenu.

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

Een **model** leert patronen herkennen aan de hand van voorbeelden. Een **annotatie** geeft aan wat er in een voorbeeld te zien is, zoals een kader rond een cel. Een **masker** heeft dezelfde afmetingen als het beeld en markeert welke pixels bij een gebied horen. In het portaal kunt u segmenteren en tellen. De onderzoeksbenchmark test ook classificatie van volledige beelden.

## 3. Controleer een telling

1. Open vanuit de balk van uw instelling de oefenomgeving en kies de teloefening. Noteer het referentieaantal.
2. Verander de betrouwbaarheidsdrempel, de minimale score om een detectie mee te tellen. Bekijk welke objecten verdwijnen wanneer u de drempel verhoogt.
3. Tel gemiste objecten en extra detecties afzonderlijk. Stel dat er **10** referentiecellen zijn en de detector **9** objecten vindt, waaronder één stukje vuil. Dan zijn **8** echte cellen gevonden, **2** gemist en **1** object te veel geteld. Een totaal dicht bij tien kan fouten verbergen.

## 4. Raadpleeg de catalogus en controleer de bronnen

Probeer “Ik wil elkaar rakende cellen tellen op 2D-microscoopbeelden. Mijn annotaties zijn kaders. Welke modellen zijn op vergelijkbare beelden geëvalueerd?” Open een aangehaalde studie. Controleer wat er is geteld, wie de beelden annoteerde en of een andere instelling het model heeft getest. Een leeg veld op de studiekaart vraagt om verdere controle. De presentator kan het antwoord voorlezen.

## Kies een uitdaging

**Krijgt u de Dice-score weer op 1?** Kies in [Een beeld annoteren](image-annotation.md) **Voorbeeld proberen**. Kleur één schijf in en exporteer het masker als PNG. Selecteer dat bestand onder **Twee maskers vergelijken**. De Dice-score is 1. Zet één streep op een andere schijf en bereken de score opnieuw. De score daalt. Wat gebeurt er als u die streep ongedaan maakt en opnieuw rekent?

**Wat betekent 0,512?** Zoek naar `unet` in de [segmentatiecatalogus](knowledge.md#resultaten-uit-dezelfde-studie-vergelijken). Op CVC-ColonDB haalt U-Net een gemiddelde Dice-score van 0,512. Welk kolomkopje verklaart de andere waarde, 0,444? Controleer uw antwoord in [tabel 2 van het artikel](https://arxiv.org/pdf/2006.11392v4#page=7).

**Zijn de trainingsbeelden klaar voor gebruik?** Download het [fictieve profiel](knowledge.md#profile-the-input-data-on-site) in de catalogus en voeg het toe. Kies **Segmentatie** en dan **Profiel controleren zonder te zoeken**. Slechts één van de twee trainingsbeelden heeft een masker. Welke controle valt weg doordat bij de validatie een pseudoniem ontbreekt?

**Wie mag een collega uitnodigen?** Wissel in de [rondleiding](index.html) van **Ziekenhuis** naar **Universiteit**. Bij Horizon beheert Camille de uitnodigingen. Wat kan ze als lid bij Valmont nog raadplegen?

## Verder lezen

- **Onderzoek of analyse** — [bereid een beeld en een masker voor](workshop.md), [lees het wetenschappelijke bewijs](knowledge.md) of [vergelijk resultaten in de tijd](benchmark.md).
- **Eigenaar** — [beheer het team en de takenwachtrij](workshop.md) en [plan een studie met een ander ziekenhuis](federation.md).
- **ICT-team** — [installeer de dienst](hospital-installation.md), [bekijk de architectuur](architecture.md) en [configureer versleutelde aggregatie](secure-aggregation.md).
