# Orthanc research connector

**English** · [Français](fr/orthanc.md) · [Nederlands](nl/orthanc.md) · [Deutsch](de/orthanc.md)

An institution owner can request an object count for one DICOM instance or a series in the hospital’s Orthanc server. Configure the connector on the hospital’s worker before submitting the first count.

- Add its exact tenant schema to `ORTHANC_TENANTS`, a comma-separated list.
- Set `ORTHANC_TENANT`, `ORTHANC_URL`, `ORTHANC_USER` and `ORTHANC_PASSWORD_FILE` on its worker. Compose uses a site prefix, for example `ALPHA_ORTHANC_URL` and `ALPHA_ORTHANC_USER`.
- Mount the service password read-only at `/site/orthanc-password`. Use `ORTHANC_CA_FILE` if the server uses a private certificate authority. Give each hospital or team its own service identity and scope its access to the authorized resources.

1. In the authenticated imaging workshop, select instance counting. Choose **DICOM instance** or **DICOM series** under **Orthanc**, then paste its 44-character Orthanc ID. Leave the file inputs empty.
2. The portal stores the retrieval descriptor encrypted. The assigned hospital worker retrieves the authorized series metadata and DICOM instances over the Orthanc REST API. It names slices locally by index and removes its private temporary directory after the job. Raw PACS images stay on the hospital worker. The portal receives the encrypted counting result.
3. Inspect the result's per-plane counts, classes, confidences and boxes. The importer accepts single-frame slices, with up to 64 instances, 64 MiB per instance and 512 MiB per job. It rejects redirects, oversized responses, duplicate instances, unsupported modalities or frames and a mismatched tenant. The `case` number follows the order of the `Instances` array returned by Orthanc, which can differ from anatomical slice order. Use `cases[].orthanc_instance_id` in the encrypted counting report to identify the source of each result, including a single-instance result. The connector uses the JSON series resource and the original DICOM file endpoint. [Orthanc REST API](https://orthanc.uclouvain.be/book/users/rest.html)

Set an HTTPS URL for any remote server. Explicit HTTP is supported on loopback for the synthetic test. Restrict the worker identity at the Orthanc authorization proxy to the approved study resources and the required GET routes. Standard Orthanc basic authentication by itself does not implement study-level authorization. Keep PACS read/access auditing active on the hospital server. The connector sends no writes to the PACS. Its integration test provisions its own synthetic DICOM in a disposable Orthanc instance. [Orthanc access control](https://orthanc.uclouvain.be/book/faq/security.html)
