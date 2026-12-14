# Practica 25–32 · Controleer de uitkomst voordat u erop vertrouwt

[English](../audit-labs.md) · [Français](../fr/audit-labs.md) · **Nederlands** · [Deutsch](../de/audit-labs.md)

[Practica 1–8](drift-lab.md) · [Practica 9–16](more-labs.md) · [Practica 17–24](advanced-labs.md)

Kies een practicum, voorspel de uitkomst aan de hand van de tabel en open de uitwerking. Zet JavaScript aan om instellingen te wijzigen en uw werkboek te downloaden. Offline kunt u `docs/drift-lab.html` openen.

De tabellen gebruiken kleine openbare steekproeven. We hebben de kaders, gesimuleerde fouten en te controleren beweringen voor deze practica gemaakt. Voer de opdrachten uit vanuit `imaging/` met de meegeleverde gegevens. Bij het eerste gebruik kan `uv` afhankelijkheden downloaden.

## 25. Drie munten, vier detecties

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/stitch)

Een gesimuleerde detector ziet de middelste munt op deze foto van munten uit Pompeï twee keer. Kies de hoogste beschikbare IoU-drempel waarbij elke munt maar één keer meetelt.

> De twee middelste kaders zijn even hoog. Hun doorsnede is 38 pixels breed en hun vereniging 56 pixels. Vanaf de gekozen drempel behoudt het atelier de detectie met de hoogste score.

![Drie munten uit Pompeï](../practical-data/audit/coins.png)

| IoU-drempel | Behouden kaders |
| --- | --- |
| 0,4 | 3 |
| 0,6 | 3 |
| 0,8 | 4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals stitch
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies 0,6. De verhouding 38/56 is ongeveer 0,679. Bij 0,4 en 0,6 voegt het atelier de twee middelste kaders uit verschillende tegels samen. Bij 0,8 blijven alle vier de kaders staan.

De tegels beginnen in kolom 0 en 52. De detectie met score 0,95 krijgt voorrang op die met 0,80. Het atelier vergelijkt detecties van dezelfde klasse uit verschillende tegels. Twee naburige objecten uit dezelfde tegel blijven gescheiden.

</details>

## 26. Houd het kader om de arend na het bijsnijden

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/crop)

Het kader van de arend loopt van (110, 81) tot (197, 302). De uitsnede van 160 × 250 pixels begint bij (80, 60). Welke waarden moet u aftrekken om het kader op dezelfde plek rond de vogel te houden?

> De linkerbovenhoek van de uitsnede wordt (0, 0). Verschuif beide hoeken van het kader even ver.

![Arend op een zitstok](../practical-data/audit/eagle.png)

| Aftrekken van x (px) | Aftrekken van y (px) | Lokaal kader |
| --- | --- | --- |
| 0 | 0 | (110, 81) → (197, 302) |
| 0 | 60 | (110, 21) → (197, 242) |
| 60 | 0 | (50, 81) → (137, 302) |
| 60 | 60 | (50, 21) → (137, 242) |
| 80 | 0 | (30, 81) → (117, 302) |
| 80 | 60 | (30, 21) → (117, 242) |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals crop
```

<details>
<summary>Bekijk de uitwerking</summary>

Trek 80 af van x en 60 van y. Het kader loopt nu van (30, 21) tot (117, 242). Als u op beide assen 60 aftrekt, past het kader ook in het beeld, maar staat het 20 pixels te ver naar rechts.

Het atelier controleert de grenzen en de volgorde van de coördinaten. Het practicum vergelijkt ook de positie met het oorspronkelijke kader. De getoonde fout is de som van de absolute afwijkingen op beide assen.

</details>

## 27. Kan een hogere Dice-score een verdwenen cijfer verbergen?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/paired)

De zes Semeion-cijfers hebben aanvankelijk een gemiddelde Dice-score van 0,7809. Kies de variant die het gemiddelde verhoogt en met elk oorspronkelijk cijfer minstens één pixel gemeen heeft.

> Vergelijk de stroken cijfer voor cijfer. In het gemiddelde valt een lege voorspelling voor één cijfer nauwelijks op.

![Oorspronkelijke cijfers](../practical-data/audit/digits.png)

| Variant | Gemiddelde Dice | Cijfers zonder overlap |
| --- | --- | --- |
| A | 0,8333 | 1 |
| B | 0,8064 | 0 |
| C | 0,6552 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals paired
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies B. De gemiddelde Dice-score stijgt tot 0,8064 en alle zes de cijfers behouden enige overlap. A haalt 0,8333 maar wist de nul. C behoudt de zes cijfers met een gemiddelde onder de uitgangswaarde.

De oorspronkelijke inkt vormt de referentiemaskers. We wissen elke derde kolom, vanaf de eerste voor de uitgangswaarde en vanaf de tweede voor B. C wist om de andere kolom. Elk cijfer telt één keer mee in de gepaarde vergelijking. De weglatingen zijn gesimuleerd.

</details>

## 28. Wat beschrijft het label van een Landsat-venster?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/target)

Elk venster van 3 × 3 pixels heeft vier spectrale banden en slechts één label voor de middelste pixel. Kies de taak die deze annotaties ondersteunen en de band met de hoogste middenwaarde in het eerste venster.

> De bodemklasse in het midden geeft geen informatie over de omtrek of het aantal objecten. Vergelijk de vier waarden van de middelste pixel.

| Band | Middelste pixel |
| --- | --- |
| 1 | 92 |
| 2 | 112 |
| 3 | 118 |
| 4 | 85 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals target
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies classificatie en band 3. De middelste pixel heeft daar waarde 118, tegenover 92, 112 en 85 in de andere banden. Elk van de zes vensters heeft een doelklasse.

Kenmerken 17 tot en met 20 van elke rij beschrijven het midden. De profielcontrole bepaalt welk type annotatie beschikbaar is. Ze kan de klasse van de acht aangrenzende pixels niet afleiden en garandeert evenmin dat een model vier banden verwerkt.

</details>

## 29. Vul een onvolledige levering graankorrels aan

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/balance)

Seeds bevat 70 korrels per klasse. Na een gesimuleerde uitval blijven er 70, 50 en 30 over. Herstel zo weinig mogelijk rijen van de derde klasse tot de grootste afwijking hoogstens 8 procentpunten bedraagt.

> Bereken na elke toevoeging het aandeel van elke klasse met het nieuwe totaal. Vergelijk elk aandeel met een derde.

| Herstelde rijen | Aantal per klasse | Grootste verschil (punten) |
| --- | --- | --- |
| 0 | 70 / 50 / 30 | 13,3333 |
| 10 | 70 / 50 / 40 | 10,4167 |
| 20 | 70 / 50 / 50 | 7,8431 |
| 30 | 70 / 50 / 60 | 5,5556 |
| 40 | 70 / 50 / 70 | 7,0175 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals balance
```

<details>
<summary>Bekijk de uitwerking</summary>

Herstel 20 rijen. Bij 70, 50 en 50 korrels is het aandeel van de eerste klasse 70/170. Het verschil met een derde is ongeveer 7,84 punten. Met 10 herstelde rijen bedraagt het nog 10,42 punten.

Probeer daarna 30 en 40 rijen. Het verschil neemt weer toe omdat de tweede klasse ondervertegenwoordigd blijft. De grens van 8 punten is voor deze oefening gekozen. Een verschuiving in de verhoudingen bewijst op zichzelf geen opzettelijke datamanipulatie.

</details>

## 30. Behoud de nauwkeurigheid vóór versleuteling

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/fixed)

Deel de drie Airfoil-niveaus van 126,201, 125,201 en 125,951 dB door hetzelfde getal. Zoek de deler die de waarden binnen −32 tot 32 houdt en de maximale reconstructiefout onder 1 µdB brengt.

> De encoder vermenigvuldigt met 2²⁰ en rondt af op het dichtstbijzijnde gehele getal. Reken na het decoderen terug naar de oorspronkelijke eenheid voordat u de fout bepaalt.

| Deler | Maximum na deling | Maximale fout (µdB) |
| --- | --- | --- |
| 1 | 126,201 | Buiten bereik |
| 2 | 63,1005 | Buiten bereik |
| 4 | 31,55025 | 0,2136 |
| 8 | 15,77512 | 3,6011 |
| 16 | 7,88756 | 4,0283 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals fixed
```

<details>
<summary>Bekijk de uitwerking</summary>

Deel door 4. Het maximum daalt tot 31,55025 en de grootste fout bedraagt ongeveer 0,2136 µdB. Bij deling door 2 vallen de waarden buiten het bereik. Bij deling door 8 stijgt de fout tot 3,6011 µdB.

Deze oefening gebruikt de vastekommacodering die aan de versleutelde aggregatie voorafgaat. De geluidsniveaus dienen als rekenvoorbeeld. Het practicum voert geen versleuteling of akoestische middeling uit.

</details>

## 31. Het juiste getal in de verkeerde kolom

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/cell)

Op 1 januari 2011 om middernacht vermeldt Bike Sharing 13 verhuringen aan geregistreerde gebruikers. Zoek de cel die deze uitspraak ondersteunt. Tel rijen en kolommen vanaf 1 en tel de koppen mee.

> Het getal 13 komt twee keer voor. Controleer het uur links en de gebruikersgroep boven aan de kolom.

| Uur | Incidenteel | Geregistreerd | Totaal |
| --- | --- | --- | --- |
| 0 | 3 | 13 | 16 |
| 1 | 8 | 32 | 40 |
| 2 | 5 | 27 | 32 |
| 3 | 3 | 10 | 13 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals cell
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies rij 2, kolom 3. In rij 5, kolom 4 staat hetzelfde getal voor het totale aantal verhuringen om 3 uur. De controle wijst die tweede cel af.

Het practicum zet vier CSV-rijen om in een tabel. Het atelier controleert de waarde, de koppen en de samengevoegde cellen. De oefening meet de kwaliteit van optische tekenherkenning niet.

</details>

## 32. Onderbouw een getal in een samenvatting

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/citation)

Hoeveel mijl per gallon haalt de Chevrolet Chevelle Malibu volgens Auto MPG? Kies de waarde en het fragment dat uitsluitend naar die vermelding verwijst en het genoemde getal bevat.

> De gegevens van Chevrolet en Plymouth bevatten deels dezelfde woorden en getallen. Lees elk voorgesteld citaat afzonderlijk.

| # | Brongegevens |
| --- | --- |
| 1 | chevrolet chevelle malibu · 8 cyl · 18 mpg |
| 2 | buick skylark 320 · 8 cyl · 15 mpg |
| 3 | plymouth satellite · 8 cyl · 18 mpg |

| # | Fragment |
| --- | --- |
| A | 8 cyl · 18 mpg |
| B | chevrolet chevelle malibu |
| C | malibu · 8 cyl · 18 mpg |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals citation
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies C en 18 mpg. Fragment A komt ook bij de Plymouth voor. B noemt de juiste auto maar mist de waarde. C verbindt het model met het getal 18.

De fragmenten zijn beknopte weergaven van de gegevensvelden. Het atelier controleert of het citaat uniek is en de genoemde getallen bevat. De lezer moet de betekenis van de volledige bewering nog beoordelen. Er komt geen generatief model aan te pas.

</details>

## Gegevens en licenties

[Makers, bewerkingen en controlesommen](../practical-data/audit/SOURCES.txt)

- 25 · [Coins](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.coins)
- 26 · [Eagle](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.eagle)
- 27 · [Semeion Handwritten Digit](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
- 28 · [Statlog (Landsat Satellite)](https://archive.ics.uci.edu/dataset/146/statlog+landsat+satellite)
- 29 · [Seeds](https://archive.ics.uci.edu/dataset/236/seeds)
- 30 · [Airfoil Self-Noise](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise)
- 31 · [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset)
- 32 · [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg)
