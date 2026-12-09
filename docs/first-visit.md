# Your first visit to the imaging workshop

**English** · [Français](fr/first-visit.md) · [Nederlands](nl/first-visit.md) · [Deutsch](de/first-visit.md)

Imagine you are counting cells in a microscope image. You can practise the decisions in this guide with a member account and the built-in synthetic exercise. You need a browser. You can leave the installation, command line and patient records aside.

## 1. Find your workspace

Open the address in your invitation. Sign in, choose your language and check the institution or team name at the top. A workspace (also called a *tenant*) groups its members, permissions and jobs. If you have no account yet, the [pictured tour](index.html) shows an owner’s and a member’s views.

## 2. Choose what you want to measure

```mermaid
flowchart TD
    Q["What is your question?"]
    Q --> S["Which pixels belong to the tissue?"]
    S --> M["Segmentation produces a mask"]
    Q --> C["How many separate cells are visible?"]
    C --> N["Counting gives positions and a count"]
    Q --> L["Which group does this whole image belong to?"]
    L --> K["Classification gives one label"]
```

A **model** is a program trained on examples. An **annotation** is a reference supplied with an example, such as a box around a cell. A **mask** is an image of the same size where marked pixels trace a region. The portal offers segmentation and counting. Whole-image classification is available in the research benchmark.

## 3. Try a counting decision

1. Open **Practice workshop** from the institution header and choose the counting exercise. Read the reference count.
2. Change the confidence threshold. This is the minimum score a detection needs to be counted. Compare which objects disappear when you raise it.
3. Count missed objects and extra detections separately. Suppose there are **10** reference cells and the detector finds **9** objects, including one piece of debris. It found **8** real cells, missed **2** and counted **1** extra object. A total close to ten can hide mistakes.

## 4. Ask the catalogue and check its evidence

Try “I want to count touching cells in 2D microscopy images. My annotations are boxes. Which models have been evaluated on similar images?” Open a cited study. Check what it counted, who annotated its images and whether another institution tested the model. An empty evidence field means that information still needs checking. The optional presenter can read the response aloud.

## Where to go next

- **Researcher or analyst** — [prepare an image and a mask](workshop.md), [interpret model evidence](knowledge.md), or [compare results over time](benchmark.md).
- **Workspace owner** — [manage the team and job queue](workshop.md), then [plan a study with another hospital](federation.md).
- **Hospital IT team** — [install the service](hospital-installation.md), [inspect the service map](architecture.md) and [configure encrypted aggregation](secure-aggregation.md).

[Annotate a sample and segment a region](image-annotation.md).
