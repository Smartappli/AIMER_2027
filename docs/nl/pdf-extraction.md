<a id="extracting-evidence-from-research-pdfs"></a>

# Uit onderzoek verkregen bewijsmateriaal PDFs

[English](../pdf-extraction.md) · [Français](../fr/pdf-extraction.md) · **Nederlands** · [Deutsch](../de/pdf-extraction.md)

De workshop gebruikt PDFium voor inheemse passages en een aparte Docling werknemer voor gescande pagina's en herziene bewijstabellen. De onderstaande gekoppelde evaluatie heeft deze routeringsbeslissing meegedeeld [Artikel-indexering](knowledge.md#watch-retrieve-and-index-research-pdfs)

<a id="what-was-measured"></a>

## Wat werd gemeten?

Beide motoren lezen dezelfde vijf complete documenten, in totaal 34 pagina's. De drie gepubliceerde papers gebruiken hun originele paginatie. Een vierde document bevat een synthetische twee-ziekenhuis Dice tabel en twee korte tekst kolommen. Het renderen van dat document op 216 dpi levert de vijfde, alleen een afbeelding PDF op. Alle modellen liepen lokaal op CPU met het netwerk losgekoppeld.

| Document | Referentie voor het controleren van de output |
| --- | --- |
| De medische segmentatie Decathlon, 13 pagina's | Artikeltitel en artikel DOI op fysieke bladzijde 1. [Gepubliceerde PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet, 11 bladzijden | Vier gemiddelde Dice en gemiddelde IoU resultaten voor U-Net op ColonDB en U-Net++ op ETIS, tabel 2 op fysieke pagina 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 bladzijden | Vier IoU-resultaten voor U-Net, Wide U-Net en UNet++ met en zonder diep toezicht, tabel 3 op fysieke bladzijde 7. [arXiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Synthetische native pagina en de gescande tweeling | Vier model-, ziekenhuis- en dobbelstenencombinaties per document plus vier woorden met een gedefinieerde kolomleesvolgorde [Fixatie- en referentiewaarden](../../imaging/benchmarks/pdf_extraction.py) |

De geautomatiseerde score vereist de exacte afgedrukte decimaal op de verwachte pagina. De attribution check vereist bovendien een lezer om de juiste modelvariant, populatie, metriek en waarde te herstellen van de output op die pagina. Het gebruikt de titel, rijtitels, cohortlabels en kolomvolgorde. De herziening gebruikte de volledige uitgepakte pagina. Een opgehaalde 1,200-karakter passage kan minder context bevatten. Alle referentiewaarden zijn gespecificeerd voordat ze werden gebruikt Docling.

<a id="findings"></a>

## Bevinding

| Controleren | Workshop PDFium | Docling met Tesseract |
| --- | ---: | ---: |
| Titel en DOI op de verwachte bladzijde | 2/2 | 2/2 |
| Voorgeselecteerde waarden toe te rekenen op de twee gepubliceerde resultaatpagina's | 8/8 | 8/8 |
| Voorgeselecteerde waarden toe te rekenen op de synthetische pagina | 4/4 | 4/4 |
| Voorgeselecteerde waarden toe te schrijven aan de gescande tweeling | 0/4 | 4/4 |
| Synthetische documenten met juiste leesvolgorde in twee kolommen | 0/2 | 0/2 |

| CPU kosten voor het volledige 34 pagina corpus | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Warm pass, som van de conversietijden per document | 0.474 s | 60.943 s |
| Totale wandtijd, vers proces en twee passen | 1.143 s | 134.284 s |
| Piekmonsterde procesboom RSS over beide passen | 160.8 MiB | 3,212.9 MiB |

De metingen gebruikten een Intel Core Ultra 7 255H onder Linux/WSL2, Python 3.15.2, CPU PyTorch 2.15.0, Heron lay-out, TableFormer accurate en Tesseract 5.5.0 Engels OCR. Afhankelijkheid installatie en model downloads vooraf timing. Twee pasjes gaven identieke geautomatiseerde scores terug. Deze timingn beschrijven één machine. [Machineleesbare basislijn](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling geretourneerde tabelcellen met expliciete rijen en kolommen. Bijvoorbeeld, de UNet++ tabel behield het verschil tussen **33.45%** IoU zonder diep toezicht en **32.12%** met het voor dikke darm poliepen. Beide waarden bleven ook uit de tekst van PDFium te halen. Op de scan heeft PDFium een lege pagina teruggegeven en Docling beide modelnamen, zowel ziekenhuizen als alle vier Dice waarden teruggekregen. [UNet++ tabel 3](https://arxiv.org/pdf/1807.10165v1#page=7)

Bij een verdere inspectie is een fout vastgesteld buiten de vooraf gespecificeerde cellen. Op dezelfde PraNet pagina Docling plaatsten drie methodenamen in één cel van tabel 3 en lieten de volgende twee methode cellen leeg. De numerieke waarden overleefden. PDFium elk van deze namen naast zijn cijfers bewaard. Het bevorderen van een getal dat alleen gebaseerd is op het verschijnen van een gestructureerde tabel, kan het resultaat van een ander model aan een aanbeveling toekennen. [PraNet tabel 3](https://arxiv.org/pdf/2006.11392v4#page=7)

Het monster bevat drie Engelstalige artikelen en een schone synthetische scan. Het meet extractie en toeschrijving op geselecteerde pagina's. Er werden geen patiënten, gedegradeerde scans, andere talen, zoekrankings of chatbot antwoorden geëvalueerd. De toeschrijvingscontrole had een enkele beoordelaar.

<a id="indexing-decision"></a>

## Indexeringsbesluit

PDFium publiceert de oorspronkelijke tekst eerst. De indexeeragent wacht in individuele gescande pagina's en de precieze pagina's waarnaar wordt verwezen door beoordeelde metrische cellen. De Docling werker haalt de gearchiveerde bytes door SHA-256, isoleert een fysieke pagina en loopt Tesseract, Heron en TableFormer lokaal. PostgreSQL registreert de fysieke pagina, het gedrukte tabelnummer, een rij en kolom met inbegrip van koppen, herziene etiketten, waargenomen bijschrift en verificatiestatus. Een samengevoegd modellabel of een mismatch laat de cel gemarkeerd voor beoordeling.

De paginawerker controleerde de elf samengestelde metrieken op de originele edities van vijf papers. Het bevestigde acht, waaronder de twee UNet++ cohorten, vier PraNet vergelijkingen, ResNet-18 top-1 fout en YOLO mAP. In de U-Net elektronenmicroscopie tabel, bevatte de geëxtraheerde derde rij de scores van de volgende methode. Alle drie de cellen werden gemarkeerd voor herziening. De kaarten behouden hun oorspronkelijke herziene waarden en fysieke coördinaten. [U-Net tabel 1, bladzijde 6](https://arxiv.org/pdf/1505.04597v1#page=6)

De native reader staat 40 seconden per document toe en stelt een 768 MiB adres-ruimtelimiet op Linux in. De Docling container ontvangt twee CPUs en 5 GiB, met een 180-seconde subproces deadline per pagina. Zijn gepinde modelgewichten schip in de afbeelding. Docling Grafiek heeft betrekking op de latere extractie van entiteiten en relaties. [Begrenzing van werknemers](../../imaging/workshop_ml/pdf_text.py) · [Conversie-opties](https://docling-project.github.io/docling/usage/advanced_options/) · [Grafiek aankoppelen](https://docling-project.github.io/docling-graph/)

De standaard Docling 2.157.0 distributie verklaart ook `pypdfium2` als afhankelijkheid. Het overschakelen van de parser op die distributie zou nog steeds PDFium bindingen installeren. [Gepinde pakketmetadata](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## De vergelijking herhalen

Gebruik een geïsoleerde Linux checkout met Python 3.15.2, de afgesloten CPU imaging omgeving van de workshop, een C/C++ toolchain voor pakketten die als bron worden gedistribueerd en Tesseract 5.5 met Engelse en oriëntatiegegevens. Bewaar de drie exacte PDFs die hierboven als `msd.pdf`, `pranet.pdf` en `unetplusplus.pdf` zijn gekoppeld in een lokale map. Het harnas controleert hun hashes. De papieren en alle teksten blijven in dat adresboek staan.

```sh
cd imaging
uv sync --locked --extra rag
uv pip install --python .venv/bin/python 'docling==2.157.0'
export DOCLING_ARTIFACTS_PATH="$PWD/reports/docling-models"
.venv/bin/hf download docling-project/docling-layout-heron model.safetensors config.json preprocessor_config.json \
  --revision 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-layout-heron"
.venv/bin/hf download docling-project/docling-models model_artifacts/tableformer/accurate/tableformer_accurate.safetensors model_artifacts/tableformer/accurate/tm_config.json \
  --revision fc0f2d45e2218ea24bce5045f58a389aed16dc23 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-models"
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 OMP_THREAD_LIMIT=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
.venv/bin/python -m benchmarks.pdf_extraction prepare /path/to/papers
.venv/bin/python -m benchmarks.pdf_extraction run /path/to/papers --repeats 2
```

Elke motor krijgt een nieuw proces. De eerste pas bevat model initialisatie en de tweede hergebruikt het. De moedermonstert het ingezeten geheugen van het proces en de afstammelingen ervan elke 20 ms, inclusief OCR subprocessen. Gedeelde pagina's kunnen in meer dan één proces worden geteld. `run.json` bevat per document tijden en pagina scores, `resources.json` registreert totale wandtijd en bemonsterd piekgeheugen, en `inputs.json` identificeert de bytes vergeleken. Gebruik de per-pagina beoordelingsbestanden voor toeschrijving. [Harnas](../../imaging/benchmarks/pdf_extraction.py)
