# Kan een stabiele score een probleem verbergen?

[English](../drift-lab.md) · [Français](../fr/drift-lab.md) · **Nederlands** · [Deutsch](../de/drift-lab.md)

Twee camera’s delen één dashboard. De Dice-score van het ziekenhuis staat nog altijd op 0,5. Voor de volgende sessie hebt u tijd om één camera te controleren. Welke kiest u?

[Los de acht raadsels op in uw browser](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/swap). Kies een van de drie antwoorden en lees meteen de uitleg. Als u van taal wisselt, blijven uw antwoorden bewaard. Als u de pagina opnieuw laadt, verdwijnen ze.

Wilt u offline spelen? Open `docs/drift-lab.html` uit uw lokale kopie van het project in een browser waarin JavaScript is ingeschakeld en kies uw taal. De quiz gebruikt de resultaten die Python vooraf op basis van kunstmatige beelden heeft berekend.

Kies **Beelden en maskers** om de annotatie met de voorspelling te vergelijken. Zoek in oefening 7 de twee even grote maskers die elkaar nergens overlappen.

Om de resultaten zelf te berekenen, voert u de onderstaande opdrachten uit in de map `imaging/`. Hiervoor hebt u `uv` nodig. Bij de eerste start kan `uv` de benodigde pakketten downloaden. Elke opdracht maakt kleine beelden en maskers in een tijdelijke map, voert de vergelijking uit en ruimt de bestanden weer op. De voorspellingen zijn gesimuleerd. U hebt geen patiëntgegevens, getraind model of ziekenhuisaccount nodig. De groep `demo` bevat alleen de hulpmiddelen voor beeldinvoer en berekeningen die u voor deze oefeningen nodig hebt.

Lees de pijlen van de referentieperiode naar de huidige periode. `S/*` staat voor de hele locatie, `S/A` en `S/B` voor de apparaten. `no_overlap` is het aandeel volledig gemiste positieve gevallen. `false_alarm` is het aandeel negatieve gevallen met een positieve voorspelling. `null` betekent dat er geen geschikte gevallen waren. Het overzicht toont afgeronde waarden.

## 1. Welke camera controleert u het eerst?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

| Apparaat | Intensiteit | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

<details>
<summary>Bekijk het antwoord</summary>

Begin bij A. De Dice-score daalt van 1 naar 0, terwijl die van B stijgt van 0 naar 1. De intensiteit stijgt bij A van 30 naar 70 en daalt bij B even sterk. In de gemiddelden voor de locatie ziet u daar niets van. Controleer de opname-instellingen voordat u een oorzaak aanwijst.

</details>

## 2. Twee even heldere beelden

Het beeld oogt flets. De donkerste en lichtste pixels hadden de waarden 10 en 110. Nu zijn dat 50 en 70. [Welke kolom verandert?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/contrast)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Bekijk het antwoord</summary>

Het gemiddelde is beide keren 60. Het contrast daalt wel van 50 naar 10. De Dice-score blijft hier 1.

</details>

## 3. Een perfecte Dice-score en toch vals alarm?

U hebt één positief en één negatief geval. Het positieve masker blijft perfect, maar op het negatieve beeld verschijnt een markering. [Waar ziet u dat in het rapport?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/false-alarm)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
```

<details>
<summary>Bekijk het antwoord</summary>

Ja. Het enige positieve geval is in beide perioden perfect gesegmenteerd. In de tweede periode verschijnt er ook een gebied op het negatieve beeld. `false_alarm` gaat van 0 naar 1. Aan de Dice-score van de positieve gevallen ziet u dat niet.

</details>

## 4. Waar is de oude camera gebleven?

Het team heeft tussen de sessies een camera vervangen. [Mag u de twee regels samenvoegen tot één langere reeks?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/replacement)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Bekijk het antwoord</summary>

De locatie heeft nog steeds een score. Maar `S/old` komt alleen in de referentieperiode voor en `S/new` alleen in de huidige periode. Controleer de inventaris en de aliassen voordat u een trend probeert te verklaren.

</details>

## 5. Zijn de valse meldingen verdwenen?

De eerste sessie telde één negatief geval, de tweede geen enkel. [Wat hoort er in de laatste kolom te staan?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/missing)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Bekijk het antwoord</summary>

Bij `0->null` ontbreken negatieve gevallen in de tweede periode. Pas als u die hebt beoordeeld, kunt u de frequentie van de valse meldingen vergelijken.

</details>

## 6. Drie beelden, twee personen. Is het gemiddelde 40 of 50?

Eén persoon leverde beelden met intensiteiten 10 en 30, de andere één beeld met intensiteit 80. [Hoe voorkomt u dat de eerste persoon dubbel telt?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/weights)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Bekijk het antwoord</summary>

Van de eerste persoon zijn er twee beelden met intensiteiten 10 en 30, gemaakt met verschillende apparaten. Van de tweede is er één met intensiteit 80. Bij gelijk gewicht per persoon krijgt u (20 + 80) / 2 = 50. Het gemiddelde per beeld zou 40 zijn.

</details>

## 7. Het masker bedekt de verkeerde helft

Slechts één helft van het beeld is positief. [Scoort een masker op de andere helft beter dan een masker over het hele beeld?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/disjoint)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
```

<details>
<summary>Bekijk het antwoord</summary>

De eerste voorspelling beslaat het hele beeld, terwijl slechts de helft positief is. De Dice-score is 2/3. Het volgende masker is precies groot genoeg, maar ligt aan de verkeerde kant. De Dice-score zakt naar 0 en `no_overlap` stijgt naar 1.

</details>

## 8. Kunnen twee verschillende beelden toch stabiel lijken?

Verschuif het heldere gebied samen met het masker zonder de pixelwaarden te veranderen. [Welke van de vijf maten verandert?](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/stable)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
```

<details>
<summary>Bekijk het antwoord</summary>

De twee helften zijn verschoven. De intensiteit blijft 60, het contrast 20 en de Dice-score 1. Deze maten geven de positie van de pixels niet weer. Bekijk daarom ook de beelden zelf.

</details>

## Stel zelf een grens in

Voer de twee opdrachten afzonderlijk uit. De Dice-score van A daalt met één punt. De eerste opdracht aanvaardt een daling tot en met die grens en geeft code `0`. De tweede schrijft het rapport en geeft daarna code `3` om een beoordeling te vragen. Zoek `review.outside_limits` bij `S/A`. Deze grenzen zijn alleen bedoeld voor de oefening.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Bekijk de [code die de oefenbeelden maakt](../../imaging/benchmarks/drift_demo.py).

Als u een scenario aanpast, maakt u `docs/drift-data.js` opnieuw aan met `uv run --locked --only-group demo python -m benchmarks.drift_lab` in de map `imaging/`. De test in `test_drift_demo.py` berekent de gegevens opnieuw en vergelijkt ze met het bestand dat de quiz inleest.

[Probeer de opdrachten in het portaal](first-visit.md) · [Gebruik uw eigen lokale manifesten](knowledge.md) · [Terug naar de handleidingen](README.md)
