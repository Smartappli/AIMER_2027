<a id="orthanc-research-connector"></a>

# Orthanc onderzoeksconnector

[English](../orthanc.md) · [Français](../fr/orthanc.md) · **Nederlands** · [Deutsch](../de/orthanc.md)

Een instelling eigenaar kan een instantie tellen aanvragen van één DICOM instantie of serie in het ziekenhuis Orthanc. Schakel zijn exacte huurder schema in ORTHANC_TENANTS (een komma-gescheiden lijst). Stel de overeenkomstige werknemers ORTHANC_TENANT, ORTHANC_URL, ORTHANC_USER en ORTHANC_PASSWORD_FILE in. De Compose-variabelen gebruiken prefixes zoals ALPHA_ORTHANC_URL en ALPHA_ORTHANC_USER. Mount het service-wachtwoord alleen-lezen op /site/orthanc-password. Indien nodig een betrouwbare particuliere CA met ORTHANC_CA_FILE verstrekken. Gebruik een aparte dienst-identiteit en autorisatiegrens voor elk deelnemend ziekenhuis of team.

1. In de geauthenticeerde imaging workshop, selecteer instantie tellen. Kies **DICOM instance** of **DICOM serie** onder **Orthanc**, plak dan het 44 karakter Orthanc ID. Laat de invoer van het bestand leeg.
2. De portal slaat de ophaaldescriptor versleuteld op. De toegewezen ziekenhuiswerker haalt de toegestane reeksen metagegevens en DICOM gevallen over de Orthanc REST API op. Het noemt plakjes lokaal per index en verwijdert zijn privé tijdelijke directory na de taak. Raw PACS beelden blijven op de ziekenhuiswerker. Het portaal ontvangt het versleutelde telresultaat.
3. Controleer de resultaten per vliegtuig, klassen, vertrouwen en dozen. De importeur aanvaardt enkel-frame plakken, met maximaal 64 gevallen 64 MiB per instantie en 512 MiB per baan. Het verwerpt omleidingen, oversized antwoorden, dubbele gevallen, niet ondersteunde modaliteiten of frames en een niet-gematchte huurder. De bestaande series van het ziekenhuis worden behouden. De connector maakt gebruik van de JSON reeks resource en het oorspronkelijke DICOM bestandseindpunt [Orthanc REST API](https://orthanc.uclouvain.be/book/users/rest.html)

Stel een HTTPS URL in voor elke externe server. Expliciet HTTP wordt ondersteund op loopback voor de synthetische test. Beperk de identiteit van de werknemer op de Orthanc-vergunningsproxy tot de goedgekeurde studiemiddelen en de vereiste GET routes. Standaard Orthanc basisauthenticatie zelf implementeert geen studie-niveau autorisatie. Houd PACS read/access auditing actief op de ziekenhuisserver. De connector stuurt geen schrijven naar de PACS. De integratietest voorziet in zijn eigen synthetische DICOM in een wegwerp Orthanc instantie. [Orthanische toegangscontrole](https://orthanc.uclouvain.be/book/faq/security.html)
