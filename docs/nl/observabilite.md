<a id="literature-search-and-experiment-tracking"></a>

# Literatuurzoek- en experimenttracking

[English](../observabilite.md) · [Français](../fr/observabilite.md) · **Nederlands** · [Deutsch](../de/observabilite.md)

<a id="corpus-and-retrieval"></a>

## Corpus en ophalen

De kennisdienst indexeert documenten in PostgreSQL en vectoren in Qdrant uit timm, SMP en de wetenschappelijke abstracten die zijn opgeslagen in `imaging/evidence/`. De architectuur- en papieren tabellen in de gelabelde timm documentatie identificeren modelfamilies. Elke referentie registreert of het een architectuur, een familie, een gewichtsvariant of een evaluatiemethode beschrijft. Een familiepapier kan meerdere modellen omvatten. [timm documentatie](https://huggingface.co/docs/timm/)

De LangChain arXiv connector haalt records op per identificatiecode. De PubMed connector haalt beoordeeld PMIDs terug via Entrez EFetch. De PubMed allowlist en hergebruikinformatie staan in `imaging/tools/refresh_literature.py`. Het corpus omvat *The Medical Segmentation Decathlon* van Michela Antonelli en collega's als evaluatiereferentie voor segmentatie. Artikeltoeschrijvings- en licentiegegevens worden geregistreerd in `articles.json`. arXiv verdeelt beschrijvende metagegevens onder CC0. [Artikel en licentie](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [arXiv API-termen](https://info.arxiv.org/help/api/tou.html)

Vernieuwen uit `imaging/` met netwerktoegang.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

De lokale ophaaldienst werkt offline. De catalogus, arXiv en PubMed-agenten draaien gelijktijdig wanneer live ontdekking is ingeschakeld. Het bewijsmiddel controleert de bevindingen van het onderzoek en komt overeen met de live-publicatie IDs voor catalogus citaties. Wanneer zowel `OLLAMA_URL` als `OLLAMA_MODEL` zijn geconfigureerd, kan de particuliere generator kandidaten rangschikken uit het opgevraagde bewijsmateriaal. In de reactie wordt gerapporteerd of er een gevalideerde selectie is toegepast. Klinische prestaties vereisen een aparte evaluatie van de beoogde populatie. [Woordenschat ophalen en OMOP](knowledge.md#verify-a-running-search)

<a id="langfuse-traces"></a>

## Langfuse sporen

Set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` en `LANGFUSE_SECRET_KEY` voor de kennisdienst. Herschep die dienst en zoek in de **Wetenschappelijke catalogus**. In Langfuse, open een `literature-rag` trace voor een aanbeveling of `literature-search` voor een verzoek om opvraging. De spanten rapporteren de duur van de fase, beschikbaarheid van de bron, wedstrijdtellingen en openbare aanhaling IDs. In een aanbeveling wordt ook aangegeven of particuliere generatie heeft bijgedragen. De callback laat querytekst, prompts, gegenereerde tekst en afbeeldingen weg. [Observaties van de langfuse](https://langfuse.com/docs/observability/overview)

Een geslaagde methodievraag levert een `cag-agent`-span op met `route=cag` en `generation_status=applied`. Na een mislukte CAG-poging bevat de `literature-rag`-trace `cag_status`. CAG en de optionele graaf- en vectorzoekopdrachten delen één tijdslimiet, ook voor encoders en PDF-passages. Alleen de voorziene statussen en aantallen komen in de metadata. Prompts, gidstekst en de inhoud van privékennisbanken blijven erbuiten.

<a id="mlflow-experiments"></a>

## MLflow Experimenten

Stel `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` en start het traceerprofiel.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Openen [localhost:5000](http://localhost:5000). Elke `aimer/tenant-<id>` experimentgroepen die huurder probeert. De werknemer ontvangt de job huurder ID zelfs wanneer een ziekenhuis verwerkt zijn team uploaden. Elke poging registreert taak, PyTorch versie, duur en definitieve status. Segmentatie records encoder, decoder, tijdperken en training verlies. Flower registreert het plaatselijke evaluatieverlies per ronde. Het tellen van afbeeldingen en vliegtuigtotalen.

De lokale MLflow UI is bestemd voor exploitanten. Configureer MLflow authenticatie en autorisatie of voer een privé-server per instelling uit alvorens ziekenhuisgebruikers directe toegang te verlenen. Het `mlflow-data` volume bevat trackingmetadata. Afbeeldingen, controlepunten en case-level resultaten blijven in hun aangewezen opslag. [MLflow-tracking](https://mlflow.org/docs/latest/ml/tracking/)

Stel `MLFLOW_TRACKING_URI` in het benchmarkproces om het synthetische protocol van het publiek in `aimer/benchmark/comptage` te loggen. Het registreert de commit, protocol hashes, precisie, terugroepen, betekenen absolute fout en latentie. Stel voor een privé manifest `MLFLOW_BENCHMARK_EXPERIMENT` in om de bestemming expliciet te selecteren.

De drie-ziekenhuis replay logt elke succesvolle uitvoering tot `aimer/benchmark/poisoning`. Vergelijk `subtle.detection.rate`, `coordinated.detection.rate` en `rounds.false_positive.rate` met hun `.total`, `.low95` en `.high95` broers en zussen. De `series` parameter geeft het cohort en het beleid aan, en `step_N_commit` identificeert elk historisch punt. Een tracking-schrijffout faalt bij de benchmark [Reproduceer het cohort en open de tracking UI](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Arbeidersbronnen en netwerkverkeer

Open de eigenaresse imaging workshop om het laatste monster naast elke klus te zien. Werknemers sturen metingen met voortgang, hartslag en terminal updates met behulp van de huidige lease. Wanneer het volgen is geconfigureerd, MLflow registreert een partij van resource metingen op elke 30-seconde hartslag en een laatste snapshot voor succesvolle en mislukte pogingen. De stap is seconden verlopen in die poging. De benchmark artefacten omvatten hun eigen lokale bron snapshot en velden verwerkt per seconde. [Monstername van de werknemer](../../imaging/workshop_ml/resources.py) · [Portaaltaak-updates](../../website/jobs.py)

| Meting | Toepassingsgebied en interpretatie |
| --- | --- |
| Vervallen tijd en CPU | Wandseconden, proces CPU seconden en gemiddeld CPU gebruik sinds de poging begon. Meerdere actieve CPU kernen kunnen een waarde boven 100% geven. |
| RAM | Huidige ingezeten set en hoogste bemonsterde inwoner in MiB. Het proces wordt elke seconde bemonsterd en wanneer een verslag wordt verzonden. Er kunnen zeer korte spikes tussen de monsters optreden. |
| GPU en NPU | De taak registreert het toegewezen apparaat, geheugen toegewezen door zijn PyTorch proces en de poging piek in MiB wanneer de runtime onthult hen. Hardware gebruik is een apparaat-breed percentage en kan andere toepassingen omvatten. Niet-ondersteunde tellers worden weggelaten. MLflow registreert het apparaat als een runparameter en numeriek teller met de uiteindelijke snapshot. |
| Opslag | Totaal, gebruikt en gratis GiB op het bestandssysteem met de tijdelijke map van werknemer. Waar het besturingssysteem ze blootlegt, proces lees-en schrijftellers geven overgedragen MiB over de poging. Capaciteit wordt gedeeld met andere gebruikers van dat bestandssysteem. |
| Netwerk | Toepassings bytes ontvangen voor de input van werk, controlepunten, bijdragen en Orthanc antwoorden, plus resultaat bytes overhandigd aan het HTTP transport. Totalen zijn exclusief vervoer overhead, portaalcontroleverzoeken en Flower Een onderbroken upload kan bytes bevatten die de server nooit heeft erkend. |

Het portaal accepteert middelen alleen van de scoped werknemer met de huidige lease en begint een nieuwe steekproef op retry. Metrics bevatten alleen nummers. De eigenaar **Workspace activiteit** pagina geeft de tijd, gebruiker ID, genaamd actie, HTTP resultaat en verstreken milliseconden. De acties zijn gericht op het huidige ziekenhuis of team. Voortgangspeiling en service API oproepen zijn uitgesloten. Het journaal slaat geen afbeelding, query tekst, uitnodiging token, aanvraag body of volledige URL. Stel het toegangs-, export- en bewaringsbeleid van de instelling in voor deze auditgegevens. [Werkbladjournal](../../website/activity.py) · [Toegang tot medisch-object](medical-records.md)
