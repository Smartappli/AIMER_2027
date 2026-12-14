# Practica 9–16 over beeldanalyse

[English](../more-labs.md) · [Français](../fr/more-labs.md) · **Nederlands** · [Deutsch](../de/more-labs.md)

U kunt met elk practicum beginnen of teruggaan naar [practica 1–8](drift-lab.md). Open voor offline gebruik `docs/drift-lab.html` in uw lokale kopie van het project en schakel JavaScript in. Wijzig een instelling en bekijk het resultaat. U kunt de oplossing op elk moment uitklappen. Een practicum telt pas mee als u met de juiste instellingen op **Controleren** klikt. Download het werkboek met alle voltooide practica als Markdown-bestand voordat u de pagina opnieuw laadt.

[Practica 17–24](advanced-labs.md) · [Practica 25–32](audit-labs.md) · Kunt u de pinguïn vinden zonder zijn naam te typen?

De browser toont vooraf berekende resultaten. Wilt u de waarden zelf berekenen, voer dan de opdracht bij het practicum uit in de map `imaging/`. Bij het eerste gebruik kan `uv` pakketten downloaden. De voorbeeldgegevens staan al in het project.

## 9. Welk vlak bevat de meeste heldere pixels?

[Vergelijk de vlakken 0, 1 en 2](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/planes) van de microscopieopname `cells3d`. Ze komen overeen met de dieptes 22, 34 en 46 in de oorspronkelijke reeks. De drie vlakken hebben dezelfde grijswaardeschaal. Kies het vlak met de meeste pixels die op die schaal een waarde van minstens 128 hebben.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals planes
```

<details>
<summary>Bekijk de oplossing</summary>

Kies **vlak 1**. Op diepte 34 halen 21.734 pixels de drempel. Bekijk ook vlak 2 met 8.547 heldere pixels en vlak 0 met 7.057. Aan een paar felle punten kunt u moeilijk zien hoe groot het heldere gebied is.

</details>

## 10. Hoeveel overlap hebben de tegels nodig?

[Pas het tegelraster aan op de Hubble-opname van sterrenstelsel IC 1776](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/tiles). Een volledige tegel is 704 × 704 pixels groot. Kies uit 0, 48, 96, 144 en 192 pixels de kleinste overlap waarbij de gemarkeerde rechthoek helemaal binnen één tegel valt. Let op de linkerrand van de rechthoek bij kolom 608.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals tiles
```

<details>
<summary>Bekijk de oplossing</summary>

Kies **96 pixels**. De tweede tegel begint bij 704 − 96 = 608. Zo vallen alle kolommen van 608 tot en met 831 en alle rijen van 272 tot en met 511 binnen die tegel. Probeer 48 pixels overlap. Dan begint de tweede tegel pas bij kolom 656 en mist de eerste tegel de rechterkant van de rechthoek.

</details>

## 11. Hoe ver mag het kader verschuiven?

[Schuif het gesimuleerde kader rond het koffiekopje naar rechts](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/boxes). Het met de hand getekende referentiekader blijft staan. Zoek de grootste verschuiving waarbij de IoU minstens 0,50 en kleiner dan 0,75 is. De IoU is de oppervlakte van de overlap gedeeld door de totale oppervlakte die de kaders samen beslaan.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals boxes
```

<details>
<summary>Bekijk de oplossing</summary>

Schuif het kader **80 pixels** op. Beide kaders zijn 240 pixels breed en even hoog. De overlap is 160 pixels breed en de totale breedte is 320 pixels. De IoU van 160 / 320 = 0,50 haalt precies de laagste drempel. Probeer 90 pixels. Het aantal blijft één kopje, maar het kader haalt nu geen van beide drempels.

</details>

## 12. Over welke tegel verschillen de beoordelingen?

[Vergelijk twee regels voor het silhouet van een paard](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/agreement). Het raster heeft vier rijen en vier kolommen. Volgens regel A is een tegel positief als minstens 20% van de pixels zwart is. Kies voor B een drempel waarbij de regels op precies één tegel een ander resultaat geven. Tel vanaf linksboven per rij van links naar rechts.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals agreement
```

<details>
<summary>Bekijk de oplossing</summary>

Stel **B in op 30%**. In tegel 10 op de derde rij is ongeveer 28,7% van de pixels zwart. A beoordeelt die tegel als positief en B als negatief. De regels komen bij 15 van de 16 tegels overeen. Cohens kappa is ongeveer 0,871. Zet B op 20%. De twee gelijke regels leveren nu overal dezelfde uitkomst op. Hoe juist die uitkomst is, blijft onbekend.

</details>

## 13. Zijn alle zeven klassen vertegenwoordigd?

[Vul de labels bij de kleurvlakken aan](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/coverage). Elk vlak toont de gemiddelde kleur van een gebied van 3 × 3 pixels uit de UCI-dataset *Image Segmentation*. Zorg dat elk beeld een label heeft en dat alle zeven klassen minstens één keer voorkomen. Houd beide aantallen in de gaten.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals coverage
```

<details>
<summary>Bekijk de oplossing</summary>

Herstel het label **`window`** en voeg het voorbeeld met het label **`grass`** toe. Laat daarna alleen het beeld met gras weer weg. De uitvoer van de opdracht toont nog steeds de status `ready` omdat alle zes aanwezige beelden een label hebben. In de lijst met klassen ziet u waarom het practicum nog niet voltooid is.

</details>

## 14. Hoe zwaar telt elk eiland mee?

[Laat één van de drie gesimuleerde locaties weg](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/federated). De aantallen komen uit *Palmer Penguins*. Op Biscoe zijn 168 pinguïns geregistreerd, op Dream 124 en op Torgersen 52. Eerst telt elke waarneming even zwaar mee. Geef elk van de twee overgebleven locaties 50% van het totale gewicht.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals federated
```

<details>
<summary>Bekijk de oplossing</summary>

Laat **Biscoe** weg en **schakel de bovengrens in**. Het gewicht van een locatie is hoogstens gelijk aan het totale aantal waarnemingen op de andere actieve locaties. Dream en Torgersen krijgen elk 52 van de 104 gewichtseenheden. Probeer het ook zonder Torgersen. Dan krijgen Biscoe en Dream elk een gewicht van 124. De oorspronkelijke aantallen waarnemingen blijven gelijk.

</details>

## 15. Wanneer leiden twee meldingen tot quarantaine?

[Stel de tolerantie en het quorum in](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/quorum). Drie meetstations in Peking maten in hetzelfde uur 3, 6 en 9 µg/m³ fijnstof. De gesimuleerde voorspelling is overal 4 µg/m³. Een station geeft alleen een melding als de absolute fout groter is dan de tolerantie. Zoek het hoogste gehele getal van 0 tot en met 5 waarbij precies twee stations een melding geven. Kies een quorum van twee of drie zodat die twee meldingen tot quarantaine leiden.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals quorum
```

<details>
<summary>Bekijk de oplossing</summary>

Kies **tolerantie 1 en quorum 2**. In Changping is de fout precies 1. Alleen Gucheng en Dongsi overschrijden de tolerantie met fouten van 2 en 5. Verhoog de tolerantie naar 2. Nu geeft alleen Dongsi nog een melding. Deze drempels gelden uitsluitend voor de gesimuleerde stemming.

</details>

## 16. Welke zoektermen zijn toegestaan?

[Maak een zoekopdracht bij het microscopiebeeld van David Root](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/topic). Kies drie Engelse termen voor het segmenteren van celkernen. Vergelijk uw lokale selectie met de toegestane openbare zoekopdracht. De controle gebeurt offline. Het beeld en de zoektermen blijven op uw computer.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals topic
```

<details>
<summary>Bekijk de oplossing</summary>

Selecteer **`microscopy nuclei segmentation`** en vink **`ALPHA_17`** uit. Vink de fictieve interne code daarna weer aan. De functie `guardrails.public_topic` controleert elk woord aan de hand van de openbare woordenlijst. Eén onbekend woord blokkeert de hele zoekopdracht.

</details>

## Bronnen en bewerkingen

[9–10 · Microscopie en Hubble-opname](../practical-data/views/SOURCES.txt) · [11–12 · Koffiekopje en paardensilhouet](../practical-data/review/SOURCES.txt) · [13–14 · Beeldgebieden en pinguïns](../practical-data/partitions/SOURCES.txt) · [15–16 · Meetstations en celkernen](../practical-data/decisions/SOURCES.txt)
