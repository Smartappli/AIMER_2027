# Imaging workshop documentation

**English** · [Français](fr/README.md) · [Nederlands](nl/README.md) · [Deutsch](de/README.md)

If this is your first visit, try counting three objects in a synthetic image. The exercise introduces masks, missed detections and false positives. You can also see what changes when the same person signs in as a workspace owner or as a member. [First visit](first-visit.md) · [Illustrated tour](index.html)

[Try 32 hands-on labs in your browser](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/swap). Can you spot a mirrored handwritten digit in a test set? Or find the smallest overlap that keeps the bright centre of a galaxy in one tile? Can you find the penguin without searching for its name?

Start anywhere and download one Markdown notebook of the labs you’ve passed. Open `docs/drift-lab.html` to work offline. Without JavaScript, choose a guide and open the worked solutions as you go. [Guide to labs 1–8](drift-lab.md) · [Guide to labs 9–16](more-labs.md) · [Guide to labs 17–24](advanced-labs.md) · [Guide to labs 25–32](audit-labs.md)

## Use images and models

- [Draw a mask, segment a region and count objects](image-annotation.md). Try the browser editor on a synthetic sample before opening your own image.

- [Prepare images, train and follow a job](workshop.md). Find the supported image formats, owner permissions and queue.

- [Practise and review a model](model-validation.md). Inspect explanations, the reasons for quarantine and the evidence required for release.

- [Choose a 3D presenter](scientific-avatars.md). Preview the seven figures, local voice and text-only options.

## Design a study

- [Choose a model to study](knowledge.md). Find the study population and annotations behind a recommendation, or look up who can read a workspace knowledge base.

- [Read evidence tables and scanned pages](pdf-extraction.md). Trace a metric back to its page, row and column.

- [Train a shared model](federation.md) and [decide whether to use encrypted averaging](secure-aggregation.md). Review who can see individual contributions.

- [Read the benchmark reports](benchmark.md). Check classification and segmentation on low-contrast images, counts and box locations on tiled images, and how the software handles retrieval and poisoning detection.

- [Use Orthanc](orthanc.md). Connect an authorized source of medical images at the hospital.

## Install and operate the service

- [Choose a hospital installation mode](hospital-installation.md). Create an independent portal or connect a compute node to an existing one.

- [Understand the architecture](architecture.md) and [operate the services](exploitation.md). Use the diagrams to follow an image or a literature query.

- [Protect medical records and keys](medical-records.md). Enroll institutional keys, rehearse recovery and plan rotation.

- [Observe jobs and research experiments](observabilite.md). Follow MLflow experiments, Langfuse traces and resource measurements.

- [Review security](security-review.md), [governance obligations](governance.md) and [what has been verified](verification.md) before introducing institutional data.

- [Check native platforms](native-platforms.md). Find the browser, imaging and cryptography tests for each runner and reproduce a failing check.
