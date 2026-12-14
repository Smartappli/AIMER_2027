# Practica 17–24 · Van beeldbestanden tot zoekresultaten

[English](../advanced-labs.md) · [Français](../fr/advanced-labs.md) · **Nederlands** · [Deutsch](../de/advanced-labs.md)

[Practica 1–8](drift-lab.md) · [Practica 9–16](more-labs.md) · [Practica 25–32](audit-labs.md) · Kan een hoger gemiddelde een verdwenen cijfer verbergen?

Kies een practicum, voorspel de uitkomst aan de hand van de tabel en open de uitwerking. Zet JavaScript aan om instellingen te wijzigen en uw werkboek te downloaden. Offline kunt u `docs/drift-lab.html` openen.

De tabellen zijn berekend met openbare gegevens. De bestandsinstellingen, maskers, groepsindeling en voorspelregel zijn voor deze practica gemaakt. Voer de opdracht uit vanuit `imaging/` om de berekening te herhalen. Bij het eerste gebruik kan `uv` afhankelijkheden downloaden. De gegevens zijn meegeleverd.

## 17. Herstel de oorspronkelijke grijstinten in een DICOM-beeld

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/polarity)

Elke grijswaarde L uit het HRF-beeld is opgeslagen als 255 − L. Kies de polariteit en de offset die de gemiddelde absolute fout tot nul herleiden.

> De lezer telt eerst de offset op. Bij MONOCHROME1 keert hij daarna het teken om. Volg een pixel die oorspronkelijk de waarde 38 had.

| Polariteit | Offset | Grijswaarden | Gemiddelde absolute fout |
| --- | --- | --- | --- |
| MONOCHROME2 | 0 | 126 … 217 | 56,3231 |
| MONOCHROME2 | -255 | -129 … -38 | 198,6797 |
| MONOCHROME1 | 0 | -217 … -126 | 255 |
| MONOCHROME1 | -255 | 38 … 129 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals polarity
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies MONOCHROME1 en −255. De opgeslagen waarde is 217. Na optelling van de offset krijgt u −38. De tekenomkering levert weer 38 op. Het beeld heeft opnieuw de oorspronkelijke grijswaarden van 38 tot 129.

Voor dit practicum maken we een DICOM-bestand met schaalfactor 1. De voorvertoning begrenst de weergave tot 0–255. Bij de foutberekening blijven negatieve waarden behouden.

</details>

## 18. Past het masker als de afmetingen kloppen?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/geometry)

Het beeld van een muizennier en het masker tellen allebei 160 × 160 × 3 voxels. Stel de afstand en de oorsprong langs de x-as zo in dat het atelier de voorgrondvoxels kan tellen.

> Het eerste voxelcentrum ligt op 0 µm en het laatste op 197,16 µm. Hoeveel tussenruimten zijn er bij 160 centra?

| Afstand langs x (µm) | Oorsprong op x (µm) | Laatste centrum (µm) |
| --- | --- | --- |
| 1,24 | 0 | 197,16 |
| 1,24 | 24,8 | 221,96 |
| 2,48 | 0 | 394,32 |
| 2,48 | 24,8 | 419,12 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals geometry
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies 0 µm als oorsprong en 1,24 µm als afstand. De 159 tussenruimten beslaan 197,16 µm. De rasters vallen samen en het masker telt over de drie doorsneden 8.695 voorgrondvoxels.

Verschuif de oorsprong nu met 24,8 µm. De afmetingen blijven gelijk, maar het laatste centrum ligt nu op 221,96 µm. Het atelier telt de voxels niet meer. Het oefenmasker selecteert intensiteiten vanaf 128.

</details>

## 19. Welk vak maakt de foto van Chelsea lichter als u het afdekt?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/occlusion)

Dek een van de negen vakken op de kattenfoto af. Probeer eerst zwart en daarna het gemiddelde van elk kleurkanaal. Zoek de grootste stijging van de gemiddelde helderheid.

> Het verschil is de oorspronkelijke score min de score na afdekking. Zoek de meest negatieve waarde. Nummer de vakken per rij van links naar rechts.

| Vak | Zwart | Kanaalgemiddelden |
| --- | --- | --- |
| 1 | 0,05285 | 0,00262 |
| 2 | 0,04405 | -0,00617 |
| 3 | 0,04787 | -0,00236 |
| 4 | 0,04731 | -0,00292 |
| 5 | 0,0458 | -0,00443 |
| 6 | 0,04971 | -0,00052 |
| 7 | 0,05596 | 0,00573 |
| 8 | 0,0472 | -0,00303 |
| 9 | 0,0613 | 0,01107 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals occlusion
```

<details>
<summary>Bekijk de uitwerking</summary>

Vul vak 2, midden op de bovenste rij, met de kanaalgemiddelden. Het verschil is ongeveer −0,0062. Zo wordt dit donkere deel lichter. Bij een zwarte vulling zijn alle negen verschillen positief.

De score is het gemiddelde van de RGB-componenten op een schaal van 0 tot 1. We testen hoe gevoelig die score is voor de vulkleur. Er komt geen classificatiemodel aan te pas.

</details>

## 20. Twee maskers zijn verwisseld

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/inventory)

Vergelijk uitvoer B en C met referentie A. De twee netvliesuitsneden hebben samen telkens evenveel witte maskerpixels. Bij welke uitvoer zijn de maskers aan de verkeerde beelden gekoppeld?

> Vergelijk de vingerafdrukken van de paren. Bij omkering van de rijvolgorde blijft elk paar intact.

| Uitvoer | Witte pixels | Vingerafdruk van de paren |
| --- | --- | --- |
| A | 23391 | a2c9ea15 |
| B | 23391 | a2c9ea15 |
| C | 23391 | a8a4a7f4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals inventory
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies C. De maskers van a en b zijn verwisseld. De vingerafdruk verandert, terwijl het totaal 23.391 witte pixels blijft. B keert alleen de rijvolgorde om en behoudt de vingerafdruk van A.

De maskers selecteren pixels met een groenwaarde boven 84 en hebben geen anatomische betekenis. Ook het opnieuw coderen van bestanden kan de vingerafdruk veranderen. Controleer daarom de paren.

</details>

## 21. Wie zit er in beide groepen?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/subjects)

Verdeel de zitmetingen van deelnemers 3 en 5. Houd vier waarnemingen per groep en zorg dat niemand in zowel de trainingsset als de testset voorkomt.

> Zoek voor elke deelnemer de meting tijdens het lopen. Een smartphone kan meerdere activiteiten van dezelfde persoon vastleggen.

| Deelnemer | Activiteit | Groep |
| --- | --- | --- |
| 1 | Lopen | Training |
| 1 | Zitten | Training |
| 3 | Lopen | Training |
| 3 | Zitten | ? |
| 5 | Lopen | Test |
| 5 | Zitten | ? |
| 6 | Lopen | Test |
| 6 | Zitten | Test |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals subjects
```

<details>
<summary>Bekijk de uitwerking</summary>

Plaats deelnemer 3 in de trainingsset en 5 in de testset. Deelnemers 1 en 3 blijven bij elkaar, net als 5 en 6. Omgekeerd krijgt u ook vier rijen per groep, maar dan komen twee personen in beide groepen voor.

Deze oefenverdeling gebruikt acht combinaties van deelnemer en activiteit uit de trainingsset van UCI HAR. Ze zegt niets over de gepubliceerde verdeling.

</details>

## 22. Hoeveel bloemen brengen de intervalbreedte onder één millimeter?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/bootstrap)

Neem de eerste 5, 10, 20 en 50 Setosa-bloemen uit Iris. Kies de kleinste aangeboden steekproef waarvoor het 95%-bootstrapinterval voor de gemiddelde lengte van het kroonblad smaller is dan 1 mm.

> Trek de ondergrens af van de bovengrens. De eerste bloemen in het bestand kunnen meer op elkaar lijken dan de volgende.

| Bloemen | Gemiddelde lengte (mm) | 95%-interval (mm) |
| --- | --- | --- |
| 5 | 14 | 13,4 … 14,6 |
| 10 | 14,5 | 13,9 … 15,2 |
| 20 | 14,35 | 13,74875 … 14,95 |
| 50 | 14,64 | 14,16 … 15,1 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals bootstrap
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies 50 bloemen. Het gemiddelde is 14,64 mm. Het interval loopt van 14,16 tot 15,10 mm en is dus 0,94 mm breed. Van 5 naar 10 bloemen neemt de breedte juist toe van 1,20 naar 1,30 mm.

Per omvang trekt het atelier met teruglegging 2.000 even grote steekproeven en neemt het de kwantielen 2,5% en 97,5% van de gemiddelden. De startwaarde is 2027. We veronderstellen onafhankelijke rijen. Deze deelverzamelingen leveren geen algemene ondergrens voor de steekproefomvang op.

</details>

## 23. Is de hoogste score vergelijkbaar?

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/protocol)

Een regel voorspelt klasse 3 als de flavonoïdenwaarde van een wijn maal een factor onder een drempel ligt. Zoek voor dezelfde 178 wijnen het rapport dat beide referentiecodes behoudt.

> Vergelijk de vingerafdrukken van de regel en het protocol afzonderlijk. Eén wijziging volstaat om de overeenkomst te verbreken.

| Drempel × factor | Regel | Protocol | Juiste voorspellingen |
| --- | --- | --- | --- |
| Referentie | 560da471 | 12a143cd | — |
| 1,5 × 1 | cde45a6a | 12a143cd | 165 |
| 1,5 × 2 | cde45a6a | 58c92062 | 156 |
| 2 × 1 | 560da471 | 12a143cd | 146 |
| 2 × 2 | 560da471 | 58c92062 | 166 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals protocol
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies drempel 2 en factor 1. Beide vingerafdrukken komen overeen en 146 voorspellingen zijn juist. Met factor 2 zijn er bij dezelfde drempel 166 juiste voorspellingen, maar het protocol verandert.

De vier proeven gebruiken dezelfde rijen. Een eenvoudige oefenregel vervangt een getraind model. Het atelier vergelijkt de opgegeven SHA-256-codes. Daaruit kunt u niet afleiden hoe de berekening werkelijk is uitgevoerd.

</details>

## 24. Vind de pinguïn zonder zijn naam te typen

[Open het interactieve practicum](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/search)

De index beschrijft zes dieren uit Zoo. Zet de pinguïn bovenaan met een cosinusgelijkenis van meer dan 0,90. De zoekopdracht gebruikt geen dierennamen.

> Probeer eerst veren en waterdier. Welk kenmerk onderscheidt de pinguïn van de eend in deze gegevens?

| Zoektermen | Eerste resultaat | Cosinus |
| --- | --- | --- |
| vinnen, waterdier | Baars | 0,839 |
| veren, vliegt | Kip | 0,964 |
| veren, waterdier | Pinguïn | 0,839 |
| veren, waterdier, roofdier | Pinguïn | 0,965 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals search
```

<details>
<summary>Bekijk de uitwerking</summary>

Kies veren, waterdier, roofdier. De pinguïn komt bovenaan met 0,965. Met de eerste twee termen staat hij ook bovenaan, maar met slechts 0,839.

De vertaalde kenmerken verwijzen naar de Engelse woorden in het bestand. Het atelier projecteert beschrijvingen en zoekopdrachten in dezelfde ruimte en vergelijkt hun richting. De score hangt af van de zes geïndexeerde dieren en is geen kans.

</details>

## Gegevens en licenties

[Makers, bewerkingen en controlesommen](../practical-data/fieldwork/SOURCES.txt)

- 17 · [HRF](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.microaneurysms)
- 18 · [Kidney](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.kidney)
- 19 · [Chelsea](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.chelsea)
- 20 · [Retina](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina)
- 21 · [UCI HAR](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones)
- 22 · [Iris](https://archive.ics.uci.edu/dataset/53/iris)
- 23 · [Wine](https://archive.ics.uci.edu/dataset/109/wine)
- 24 · [Zoo](https://archive.ics.uci.edu/dataset/111/zoo)
