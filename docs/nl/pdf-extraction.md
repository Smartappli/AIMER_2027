<a id="extracting-evidence-from-research-pdfs"></a>

# Onderzoeksresultaten uit pdf’s halen

[English](../pdf-extraction.md) · [Français](../fr/pdf-extraction.md) · **Nederlands** · [Deutsch](../de/pdf-extraction.md)

De werkplaats leest bestaande PDF-tekst met PDFium. Een afzonderlijke Docling-worker verwerkt gescande pagina’s en tabellen die beoordeelde studieresultaten onderbouwen. De vergelijking hieronder laat zien waarop deze taakverdeling berust. [Artikel-indexering](knowledge.md#watch-retrieve-and-index-research-pdfs)

<a id="what-was-measured"></a>

## Wat werd gemeten?

Beide programma’s lazen dezelfde vijf documenten, samen 34 pagina’s. De drie gepubliceerde artikelen behielden hun oorspronkelijke paginering. Het vierde document bevatte een synthetische tabel met Dice-scores van twee ziekenhuizen en twee korte tekstkolommen. Voor het vijfde document werd die pagina op 216 dpi als afbeelding in een PDF opgeslagen. Alle modellen draaiden lokaal op de CPU met uitgeschakelde netwerkverbinding.

| Document | Referentie voor het controleren van de output |
| --- | --- |
| De medische segmentatie Decathlon, 13 pagina's | Artikeltitel en artikel DOI op fysieke bladzijde 1. [Gepubliceerde PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet, 11 bladzijden | Vier gemiddelde Dice en gemiddelde IoU resultaten voor U-Net op ColonDB en U-Net++ op ETIS, tabel 2 op fysieke pagina 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 bladzijden | Vier IoU-resultaten voor U-Net, Wide U-Net en UNet++ met en zonder diep toezicht, tabel 3 op fysieke bladzijde 7. [arXiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Synthetische native pagina en de gescande tweeling | Vier model-, ziekenhuis- en dobbelstenencombinaties per document plus vier woorden met een gedefinieerde kolomleesvolgorde [Fixatie- en referentiewaarden](../../imaging/benchmarks/pdf_extraction.py) |

De automatische controle zoekt de exact afgedrukte waarde op de verwachte pagina. Voor juiste toeschrijving moet een lezer uit dezelfde pagina ook de modelvariant, populatie en maatstaf kunnen achterhalen. Daarbij tellen het onderschrift, de rijnamen, de cohortlabels en de kolomvolgorde mee. De beoordelaar las de volledig geëxtraheerde pagina. Een zoekfragment van 1.200 tekens kan minder context bevatten. De referentiewaarden lagen vóór de proef met Docling vast.

<a id="findings"></a>

## Resultaten

| Controle | PDFium in de werkplaats | Docling met Tesseract |
| --- | ---: | ---: |
| Titel en DOI op de verwachte bladzijde | 2/2 | 2/2 |
| Correct toegeschreven referentiewaarden op de twee gepubliceerde resultaatpagina’s | 8/8 | 8/8 |
| Correct toegeschreven referentiewaarden op de synthetische pagina met tekstlaag | 4/4 | 4/4 |
| Correct toegeschreven referentiewaarden op de gescande versie | 0/4 | 4/4 |
| Synthetische documenten met juiste leesvolgorde in twee kolommen | 0/2 | 0/2 |

| CPU-meting voor alle 34 pagina’s | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Opgewarmde uitvoering, som van de conversietijden per document | 0,474 s | 60,943 s |
| Totale doorlooptijd, nieuw proces en twee uitvoeringen | 1,143 s | 134,284 s |
| Hoogst gemeten resident geheugen voor de procesboom over beide uitvoeringen | 160,8 MiB | 3.212,9 MiB |

De meting vond plaats op een Intel Core Ultra 7 255H met Linux/WSL2, Python 3.15.2, de CPU-versie van PyTorch 2.15.0, Heron voor de pagina-indeling, TableFormer in de nauwkeurige stand en Tesseract 5.5.0 voor Engelse OCR. De vereiste software en modelgewichten waren vóór de tijdmeting geïnstalleerd. De twee uitvoeringen leverden dezelfde automatische scores op. De tijden gelden voor deze machine. [Machineleesbare basislijn](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling leverde cellen met expliciete rijen en kolommen. Voor colonpoliepen behield de UNet++-tabel bijvoorbeeld het verschil tussen **33,45%** IoU zonder deep supervision en **32,12%** met deep supervision. Uit de PDFium-tekst waren beide waarden eveneens terug te vinden. De gescande pagina leverde met PDFium geen tekst op. Docling herkende beide modelnamen, beide ziekenhuizen en alle vier de Dice-scores. [UNet++ tabel 3](https://arxiv.org/pdf/1807.10165v1#page=7)

Bij nadere controle bleek op dezelfde PraNet-pagina ook een fout buiten de vooraf gekozen cellen te staan. Docling voegde in tabel 3 drie methodenamen samen in één cel en liet de twee volgende naamcellen leeg. De cijfers bleven behouden. PDFium hield elke naam naast de bijbehorende cijfers. Wie alleen op de tabelstructuur afgaat, kan zo de score van het ene model aan het andere toeschrijven. [PraNet tabel 3](https://arxiv.org/pdf/2006.11392v4#page=7)

De steekproef omvatte drie Engelstalige artikelen en één schone synthetische scan. Eén beoordelaar onderzocht tekstextractie en de toeschrijving van meetwaarden op geselecteerde pagina’s. Patiëntgegevens, beschadigde scans, andere talen, rangschikkingen van zoekresultaten en antwoorden van de chatbot vielen buiten de proef.

<a id="indexing-decision"></a>

## Keuze van de indexeringsmethode

PDFium publiceert eerst de bestaande tekstlaag. De indexeerder zet losse scanpagina’s en pagina’s met beoordeelde tabelcellen in de wachtrij. De Docling-worker haalt het gearchiveerde document op via de SHA-256-hash, isoleert de betreffende PDF-pagina en verwerkt die lokaal met Tesseract, Heron en TableFormer. PostgreSQL bewaart pagina, gedrukt tabelnummer, rij en kolom (vanaf één, inclusief koppen), beoordeelde labels, gevonden onderschrift en verificatiestatus. Bij samengevoegde modelnamen of een afwijking blijft de cel gemarkeerd voor beoordeling.

De worker controleerde elf geselecteerde meetwaarden in de oorspronkelijke edities van vijf artikelen. Acht waarden werden bevestigd, waaronder de twee UNet++-cohorten, vier PraNet-vergelijkingen, de top-1-fout van ResNet-18 en de mAP van YOLO. In de elektronenmicroscopietabel van U-Net bevatte de uitgelezen derde rij de scores van de daaropvolgende methode. Alle drie de cellen werden voor beoordeling gemarkeerd. De kaarten behouden de oorspronkelijk gecontroleerde waarden en paginacoördinaten. [U-Net tabel 1, bladzijde 6](https://arxiv.org/pdf/1505.04597v1#page=6)

PDFium krijgt 40 seconden per document en op Linux maximaal 768 MiB adresruimte. De Docling-container krijgt twee CPU’s en 5 GiB, met een tijdslimiet van 180 seconden per pagina voor het subprocess. De vastgelegde modelgewichten zitten in de containerimage. Docling Graph is bedoeld voor de daaropvolgende extractie van entiteiten en relaties. [Limieten voor de worker](../../imaging/workshop_ml/pdf_text.py) · [Conversie-opties](https://docling-project.github.io/docling/usage/advanced_options/) · [Docling Graph](https://docling-project.github.io/docling-graph/)

De standaarddistributie van Docling 2.157.0 heeft ook `pypdfium2` als afhankelijkheid. Wie de parser vervangt door die distributie, installeert daarmee nog steeds de PDFium-bindings. [Gepinde pakketmetadata](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## De vergelijking herhalen

Gebruik een afzonderlijke Linux-checkout met Python 3.15.2, de vastgelegde CPU-omgeving voor beeldvorming, C/C++-bouwgereedschap voor bronpakketten en Tesseract 5.5 met Engelse taal- en oriëntatiegegevens. Bewaar de drie hierboven vermelde PDF-versies in een lokale map als `msd.pdf`, `pranet.pdf` en `unetplusplus.pdf`. Het testprogramma verifieert de hashes. De artikelen en de uitgelezen volledige tekst blijven in die map.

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

Voor elk programma start een nieuw proces. De eerste uitvoering omvat ook het laden van het model. De tweede hergebruikt het geladen model. Elke 20 ms meet het bovenliggende proces het residente geheugen van de hele procesboom, inclusief OCR-subprocessen. Gedeelde geheugenpagina’s kunnen meermaals zijn meegeteld. `run.json` bevat de tijden en paginascores per document, `resources.json` de totale duur en het hoogst gemeten geheugen, en `inputs.json` de identiteit van de vergeleken documenten. Gebruik de beoordelingsbestanden per pagina om de toeschrijving van waarden te controleren. [Harnas](../../imaging/benchmarks/pdf_extraction.py)
