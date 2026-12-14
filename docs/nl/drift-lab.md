# Practica 1–8 over beeldanalyse

[English](../drift-lab.md) · [Français](../fr/drift-lab.md) · **Nederlands** · [Deutsch](../de/drift-lab.md)

[Open de 32 practica](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/swap) of open `docs/drift-lab.html` in uw lokale kopie van het project om offline te werken. Schakel JavaScript in, probeer een instelling uit en klik op **Controleren**. Als u van taal wisselt, blijft uw werk bewaard. Download het werkboek met de voltooide practica als Markdown-bestand voordat u de pagina opnieuw laadt. Bij het herladen verdwijnen uw antwoorden.

U kunt met elk practicum beginnen. [Vergelijk drie doorsneden van een microscopiebeeld](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/planes) of bekijk de [handleiding voor practica 9–16](more-labs.md). De vier reeksen gebruiken hetzelfde werkboek. [Practica 17–24](advanced-labs.md) · [Practica 25–32](audit-labs.md)

De browser gebruikt vooraf berekende resultaten. U kunt de onderstaande opdrachten ook met `uv` in de map `imaging/` uitvoeren. De eerste keer kan `uv` pakketten downloaden. `drift_demo` vergelijkt kunstmatige beelden en maskers. Voor practica 3, 7 en 8 gebruikt `practicals` [openbare voorbeelden en annotaties](../practical-data/SOURCES.txt). De detecties, verschuivingen en duplicaten zijn gesimuleerd. U hebt geen patiëntgegevens, getraind model of ziekenhuisaccount nodig.

Lees de pijlen van de referentieperiode naar de huidige periode. `S/*` staat voor de hele locatie, `S/A` en `S/B` voor de camera’s. De Dice-score meet de overlap tussen maskers. Op een positief beeld is de score 1 bij volledige overeenstemming en 0 als de maskers elkaar nergens overlappen.

## 1. Welke camera moet u controleren?

De Dice-score voor de hele locatie blijft 0,5. Vergelijk de locatie met camera’s A en B. Kies de camera die een vol punt verliest en stel de toegestane daling zo in dat alleen die camera een controle vereist.

| Apparaat | Intensiteit | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

> **Extra proef**
>
> Stel de grens in op 1. Volgt er een controle zodra de grens bereikt is?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

<details>
<summary>Bekijk de oplossing</summary>

Kies A en stel de toegestane daling in op een waarde kleiner dan 1. A daalt van 1 naar 0, terwijl B stijgt van 0 naar 1. De veranderingen heffen elkaar op in het gemiddelde van de locatie. Een grens van 1 staat de volledige daling toe.

</details>

## 2. Herstel het contrast

[Stel de intensiteit van elke beeldhelft in](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/contrast). Streef voor het hele beeld naar een gemiddelde van 60 en een contrast van 50. Kijk wat er met het gemiddelde gebeurt als u de ene waarde verhoogt en de andere evenveel verlaagt.

> **Extra proef**
>
> Probeer 50 en 70. Vergelijk het beeld met de referentie.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Bekijk de oplossing</summary>

Kies 10 voor de donkere helft en 110 voor de lichte helft. Beide waarden liggen 50 eenheden van het gemiddelde. Bij 50 en 70 blijft het gemiddelde 60 en daalt het contrast tot 10.

</details>

## 3. Klopt het aantal ook als de kaders verkeerd staan?

[Bekijk het microscopiebeeld uit BBBC039](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/false-alarm). Een gesimuleerde detector tekent kaders om de celkernen. Probeer drempelwaarden van 0,4, 0,6 en 0,8 voor de betrouwbaarheidsscore. Met het selectievakje kunt u een bevestigd artefact uitsluiten. Vind alle 12 geannoteerde celkernen zonder extra kaders.

> **Extra proef**
>
> Laat het artefact staan bij 0,6. Vergelijk de doorgetrokken kaders met de gestippelde annotaties, vooral bij de twee celkernen linksonder.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
uv run --locked --only-group demo python -m benchmarks.practicals nuclei
```

<details>
<summary>Bekijk de oplossing</summary>

Kies 0,4 en sluit het artefact uit. De laatste celkern scoort 0,45 en de foutieve detectie 0,65. Bij 0,6 leveren één gemiste celkern en één extra kader toch een totaal van 12 op. Het kunstmatige voorbeeld van `drift_demo` meet een andere fout. De waarde van `false_alarm` stijgt van 0 naar 1 als er een markering op een negatief beeld verschijnt.

</details>

## 4. Volg de cameracodes

[Koppel elke code aan een periode](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/replacement) op basis van de twee regels in het rapport. Houd de reeksen gescheiden.

> **Extra proef**
>
> Lees alleen de regel voor de hele locatie. Kunt u daaruit afleiden welke code verdwenen is?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Bekijk de oplossing</summary>

Koppel `S/old` aan de referentieperiode en `S/new` aan de huidige periode. Voor de locatie is er in beide perioden een score. Controleer de inventaris en de alternatieve namen voordat u concludeert dat een camera is vervangen.

</details>

## 5. Bereken het percentage valse meldingen

[Stel de aantallen negatieve beelden in](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/missing) met en zonder vals alarm. Zorg voor vier negatieve beelden in totaal en 25% valse meldingen.

> **Extra proef**
>
> Zet beide aantallen op nul en voeg daarna één negatief beeld zonder alarm toe.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Bekijk de oplossing</summary>

Kies drie negatieve beelden zonder alarm en één met alarm. Dat geeft een aandeel van 1/4. Zonder negatieve beelden is het percentage onbepaald (`null`). Eén negatief beeld zonder alarm geeft 0%. Het rapport voor de kunstmatige beelden toont die twee situaties in omgekeerde volgorde.

</details>

## 6. Laat elke persoon even zwaar meetellen

[Wijs elk van de drie beelden toe aan P1 of P2](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/weights). P1 leverde twee beelden en P2 één. Zorg dat het gemiddelde over de twee personen 50 bedraagt.

> **Extra proef**
>
> Wijs het beeld met intensiteit 30 toe aan P2. Welk gemiddelde blijft gelijk?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Bekijk de oplossing</summary>

Wijs 10 en 30 toe aan P1 en 80 aan P2. De gemiddelden per persoon zijn 20 en 80. Het gemiddelde daarvan is 50. Het gemiddelde over de beelden blijft 40, ongeacht de indeling.

</details>

## 7. Verschuif scheuren en een stuk lucht

[Schuif beide voorspelde maskers naar rechts](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/disjoint) over de scheuren uit NCCD-PF en de lucht uit SkyFinder. Zoek de kleinste verschuiving in hele pixels waarbij de Dice-score voor de scheuren onder 0,5 komt en die voor de lucht boven 0,95 blijft. Links krijgen de vrijgekomen pixels de waarde nul. Rechts vallen pixels buiten het beeld.

> **Extra proef**
>
> Vergelijk een verschuiving van één pixel met die van twee pixels. Welk gebied verliest de meeste overlap?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
uv run --locked --only-group demo python -m benchmarks.practicals masks
```

<details>
<summary>Bekijk de oplossing</summary>

Bij twee pixels is de score ongeveer 0,365 voor de dunne scheuren en 0,996 voor het grote stuk lucht. Bij één pixel halen de scheuren nog 0,682. In het kunstmatige voorbeeld bedekt het masker de verkeerde beeldhelft. Het mist het doel volledig en `no_overlap` bereikt 1.

</details>

## 8. Herken een bewerkte kopie

[Vergelijk vier versies van een handgeschreven 3](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/stable) met het trainingsbeeld uit de UCI-verzameling. Kies eerst de kopie die alleen bij de oriëntatiecontrole opvalt. Kies daarna het cijfer uit de testset waarvoor geen van de drie controles een overeenkomst vindt.

> **Extra proef**
>
> Vergelijk de exacte kopie `A.png` met `B.bmp`, hetzelfde beeld in een ander formaat. Let op de controles van de bestanden en de pixels.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
uv run --locked --only-group demo python -m benchmarks.practicals digits
```

<details>
<summary>Bekijk de oplossing</summary>

Kies eerst het spiegelbeeld `C.png` en daarna `D.png`, de handgeschreven 3 uit de testset. Een ander bestandsformaat verandert het bestand terwijl de pixels gelijk blijven. Spiegelen verandert hun positie. In het kunstmatige voorbeeld verandert ook de positie, terwijl intensiteit, contrast en Dice-score stabiel blijven.

</details>

## Stel zelf een grens in

Voer de twee opdrachten afzonderlijk uit. De Dice-score van A daalt met één punt. De eerste opdracht aanvaardt een daling tot en met die grens en geeft code `0`. De tweede schrijft het rapport en geeft daarna code `3` om een beoordeling te vragen. Zoek `review.outside_limits` bij `S/A`. Deze grenzen zijn alleen bedoeld voor de oefening.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Bekijk [hoe het programma synthetische beelden maakt](https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/drift_demo.py). Open `imaging/benchmarks/drift_demo.py` in uw lokale kopie van het project om de code offline te lezen.

Als u een kunstmatig scenario wijzigt, maakt u `docs/drift-data.js` opnieuw aan met `uv run --locked --only-group demo python -m benchmarks.drift_lab` in de map `imaging/`. De test in `test_drift_demo.py` berekent de gegevens opnieuw en vergelijkt ze met het bestand dat de browser inleest. Genereer de voorbeelden opnieuw met de meegeleverde openbare bestanden via `uv run --locked --only-group demo python -m benchmarks.practicals rebuild`.

[Probeer de opdrachten in het portaal](first-visit.md) · [Gebruik uw eigen lokale manifesten](knowledge.md) · [Terug naar de handleidingen](README.md)
