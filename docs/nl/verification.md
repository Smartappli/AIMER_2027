<a id="workshop-verification-and-deployment-status"></a>

# Verificatie- en stationeringsstatus van de werkplaats

[English](../verification.md) · [Français](../fr/verification.md) · **Nederlands** · [Deutsch](../de/verification.md)

Dit overzicht beschrijft de controles van de Europese onderzoeksworkshop op 8 en 9 december 2026. Alle benchmarks en proeven met drie ziekenhuizen gebruikten synthetische gegevens. De literatuuraantallen verwijzen naar de toen geïnstalleerde catalogus.

| Gebied | Bewijsmateriaal en toepassingsgebied |
| --- | --- |
| Instellingen en teams | De openbare administrateur voorziet ziekenhuizen, onderzoekscentra en universiteiten. Elk kan meerdere teamhuurders hebben met onafhankelijke subdomeinen, eigenaren, leden en permissies. Django integratietests oefenen Alpha, Beta en Gamma, afzonderlijke teams, uitnodigingen, alleen-eigenaar vooruitgang, actie logging en scoped werknemer leases. [Werkbladgids](workshop.md) · [Ziekenhuis- en teamtests](../../website/test_teams.py) |
| Tijd en afhankelijkheden | Het portaal en de beeldvormingsdienst beschikken over afzonderlijke `pyproject.toml` en `uv.lock` bestanden. Het portaal richt zich op Python 3.15 en beeldpinnen 3.15.2, inclusief CI. De stack gebruikt Granian ASGI, PostgreSQL 19, RustFS, django-huurders, django-huurder-gebruikers en huurderschema's-celery. [Architectuur](architecture.md) · [Runtime en lokale subdomeinen](exploitation.md) |
| Repository-kwaliteit | Prek doet lockchecks, Ruff, mypy, djLint en django-upgrade. Pre-push runt de Django suite en coverage.py. Voor het hoofd is de controle prek vereist van Django en imaging/counting in drie ziekenhuizen. CI verplicht 90% op lijnen en branches afzonderlijk. Dependabot controleert dagelijks, met voorwaardelijke auto-merge voor compatibele kleine en patch updates. Het archief is AGPL-3.0. [Controles en bijdragegids](../../CONTRIBUTING.md) · [Bijwerken schema](../../.github/dependabot.yml) · [Licentie](../../LICENSE) |
| Beeldvorming en prestaties | Tests oefening 2D en gesneden medische beelden, SMP segmentatie met timm encoders, gezamenlijke Albumentations transformeert en Ultralytics instance counting. De benchmark traint een aparte drieklasse timm classifier. CI vergelijkt een vermeerdering van de opleiding met een ongecontroleerde controle op dezelfde hold-out gevallen. Per klasse metrieken, latentie, doorvoer en resource monsters zijn beschikbaar in de artefacten. [Benchmarks en referentiescores](benchmark.md) · [Orthanische workflow](orthanc.md) |
| Cross-hospitale opleiding | Instellingen kunnen een gedeeld model trainen op hun eigen gegevens en individuele resultaten bijhouden, opeenvolgende controlepunten overdragen of deelnemen aan Flower gemiddelden. De inheemse gRPC test maakt gebruik van drie ziekenhuis processen. De vrijgavedienst controleert herkomst, invloed, onafhankelijke prestaties en totale wederopbouw. Verdachte controleposten gaan quarantaine in en waarschuwingen staan in de rij voor MLflow. [Studiewerkstromen](federation.md) · [Vrijgavebeleid en quarantaine](model-validation.md) |
| Model voor uitleg en praktijk | De workshop biedt synthetische oefeningen en contextuele hulp in het Engels, Frans, Nederlands en Duits. Segmentatie ondersteunt ROI occlusie op een herzien model, het tellen van per-instance posities en vertrouwen, en de synthetische classifier export vaste klasse occlusie kaarten. De benchmark meet het softwaregedrag op synthetische velden. Klinische validatie vereist de studie die patiënten, apparaten en externe sites moeten uitvoeren [Praktijk, uitleg en validatie](model-validation.md) |
| Wetenschappelijk onderzoek | PostgreSQL bevat catalogusdocumenten, passages uit bewijsmateriaal en OMOP woordenschat. Qdrant levert vectorretriever, en Neo4j projecteert bewijzen en woordenschatrelaties voor door grafiek ondersteunde zoektocht. Een live-zoekopdracht `polyp segmentation` leverde acht catalogushits, vier arXiv resultaten en vier PubMed resultaten op. Beide geblindeerde ranking methoden gaven drie kandidaten terug. De agenten, input/output controles en bronstatussen zijn geïnspecteerd [Kennisarchitectuur, agenten en evaluatie](knowledge.md) |
| Bronnen en hiaten in bewijs | De timm 1.0.32 testbouw bevat 3,510 modelvermeldingen en 231 bibliografiegegevens. Elk model heeft een vermelding. TinyNeXt maakt gebruik van de uitgever DOI die in de lijst is opgenomen timm. Andere referenties kunnen een model, een gedeelde familie, een gewichtsvariant of een evaluatiemethode beschrijven. Zeven herzien model . expeditiekaarten omvatten vier verschillende catalogusmodellen en vijf papers. Bevolking, annotaties, metrics en externe validatie zijn afhankelijk van herzien bewijsmateriaal. De specifieke studies voor de overige modellen zijn open curatiewerkzaamheden. [Vernieuwen bibliografie](knowledge.md#updating-the-timm-bibliography) · [Blinde evaluatie](knowledge.md#three-hospital-blinded-evaluation) |
| Semantische woordenschat | De geïnstalleerde Athena-invoer bevatte 6,475,446 OMOP concepten en een gepubliceerde SNOMED woordenschat. Geautoriseerde instellingen moeten hun eigen woordenschatlicenties verkrijgen en behouden. Openbare armaturen zijn synthetisch. [Athena-invoer en verificatie van de woordenschat](knowledge.md) |
| Toezicht en inbewaringstelling van de sleutel | Eigenaren zien uitgebreide job resources en gebruikersacties. MLflow Opleidings-, benchmark- en quarantainetrajecten, en Langfuse traceren, hebben geautomatiseerde tests. De lokale kennis-only verificatie liep met Langfuse en optionele particuliere generatie uitgeschakeld. Gebruik van medische dossiers AES-256-GCM, ML-KEM-768, HKDF-SHA-384 en ML-DSA-65 met institutionele sleutels. Integratietests oefenen manipulatie, isolatie van huurders, rotatie, intrekking en herstel uit met behulp van een test KMS. [Toezicht](observabilite.md) · [Cryptografische architectuur](architecture.md#how-medical-records-are-encrypted-and-signed) |

Privé-kennis-base integratietests oefenen drie ziekenhuizen uit, persoonlijke en groepstoegang, intrekking van het lidmaatschap, gecodeerd PostgreSQL en Qdrant opvragen, exacte citaten en terugtrekking tijdens een vectoruitval. De reikwijdte van de openbare bibliografie en het toepassingsgebied van elke particuliere onderzoeksbasis worden onafhankelijk beoordeeld [Privé-opsporing en bronbeheer](knowledge.md#workspace-knowledge-bases)

<a id="dependency-snapshot"></a>

## Afhankelijkheid snapshot

Prek controleert beide lockbestanden, zoekt naar privésleutels en voert `uv audit --locked` uit voor het portaal of de beeldvorming zodra het bijbehorende manifest of lockbestand wijzigt. Met `prek run --all-files` worden beide controles uitgevoerd. Op 9 december 2026 waren er geen bekende kwetsbaarheden gemeld voor de 65 portaalpakketten en 243 beeldvormingspakketten. De audit meldt wel dat LangChain Community, met de arXiv- en PubMed-connectoren, gearchiveerd is.

Bij de controle van 47 directe afhankelijkheden op 9 december zijn Ultralytics en xmltodict bijgewerkt naar respectievelijk 8.4.231 en 1.1.1. Flower 1.45.0 vereist Starlette lager dan 1.4. Daarom bevat het lockbestand voor beeldvorming versie 1.3.1. De Linux-CI controleert het aggregatieprogramma ook met govulncheck.

De beeldvormingsdienst gebruikt Python 3.15.2. De Compose-configuratie legt PostgreSQL 19, Qdrant 1.20.3 en Neo4j Community 5.26.35 vast. [Compose](../../compose.knowledge.yaml) · [uv.lock](../../imaging/uv.lock)

<a id="what-remains-the-institutions-responsibility"></a>

## Wat blijft de verantwoordelijkheid van de instelling?

Alvorens gebruik te maken van patiëntgegevens, levering en productie inschrijven KMS toetsen, testen herstel met de instelling eigen beheerders, configureren toegang en bewaring voor audit records en telemetrie, en valideren elk model voor zijn beoogde populatie. Sommige wetenschappelijke aanbevelingen hebben alleen verwijzingen op familieniveau. De bewijskaart geeft aan wat voor het specifieke model en onderzoek is herzien. Cross-hospital blinded evaluatie registreert onderzoek oordelen onafhankelijk van model release.

De kaarten van het governanceregister FAIR, CRA, DORA, NIS2, de wet AI, de gegevenswet, de wet inzake gegevensbeheer en de Belgische gezondheidsgegevensverplichtingen ten aanzien van beschikbare bewijzen en verantwoordingsbeslissingen. Wettelijke toepasselijkheid, operationele aftekening en klinische validatie blijven specifiek voor de inzet [Governanceregister](governance.md) · [Veiligheidsevaluatie](security-review.md) · [Belangrijkste terugvorderingsprocedure](medical-records.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

## Wat de huidige controles aantonen

| Vraag | Bewijs en grenzen |
| --- | --- |
| Kan een beginner annoteren? | Chrome test het voorbeeld, geassisteerde selectie, export en heropenen van maskers, ongedaan maken en telkaders. Een DICOM-test controleert de oriëntatie. Annotaties worden op de werkplek opgeslagen. Gedeelde casustoewijzing, kaders met meerdere klassen en 3D-contouren vallen buiten deze versie. |
| Kunnen drie ziekenhuizen privé trainen? | De Flower-integratietest traint twee rondes met afzonderlijke synthetische beelden, vergelijkt de globale gewichten en controleert drie toestemmingen en een ondertekend vrijgavebewijs. Negatieve tests behandelen ongeldige herkomst, een ontbrekende beoordelaar, hergebruik en een onjuiste som. Beoordelaars zijn vertrouwd. Klinische werkzaamheid en postkwantumcertificering vereisen afzonderlijk bewijs. |
| Wat controleert het installatieprogramma? | Een lokale proef zette een zelfstandig ziekenhuis op en sloot via HTTPS met een private CA een tweede worker aan. Chrome test beide modi en vier talen. De opslagtest gebruikt een testsleuteldienst. Productie-DNS, fysieke acceleratoren en het echte KMS of HSM moeten ter plaatse worden getest. |
| Wat bewijst een literatuuraanbeveling? | Ze verwijst naar publicaties, bekende beperkingen en onafhankelijke evaluaties. Ontbrekende annotaties en externe validatie blijven zichtbaar onbekend. PDF’s komen uit toegestane rechtstreekse bronnen. Een citaat alleen bewijst geen geschiktheid voor een patiënt. |

In de synthetische benchmark met drie ziekenhuizen werden 31 van de 48 incidenten gedetecteerd (64,6%). Van de 48 schone rondes kregen er 10 onterecht een waarschuwing (20,8%). De controles vonden 19 van de 36 subtiele incidenten en 19 van de 24 gecoördineerde incidenten. Deze groepen overlappen. Een geslaagde regressietest bevestigt het referentiegedrag. Gemiste incidenten en valse alarmen moeten onafhankelijk worden onderzocht bij de beoogde populatie.

De test van het versleutelde transport gebruikt twee TLS-rondes met een klein convolutioneel netwerk. Andere tests trainen het timm/SMP-netwerk en controleren de normalisatiebuffers. Elk ziekenhuis moet tijd, geheugen, bandbreedte en modelkwaliteit meten met de volledige modelgrootte op eigen apparatuur.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
