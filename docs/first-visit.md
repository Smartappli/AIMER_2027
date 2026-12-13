# Your first visit to the imaging workshop

**English** · [Français](fr/first-visit.md) · [Nederlands](nl/first-visit.md) · [Deutsch](de/first-visit.md)

With a workspace member account and a browser, you can practise counting cells without installing anything or uploading patient images. Start with the workshop’s built-in example.

## 1. Find your workspace

In the workshop and catalogue, press Tab to reveal **Skip to main content**, then Enter to move past the header. The next Tab reaches a control in the main content. Each language appears under its own name in the language menu.

Open the address in your invitation, sign in and choose your language. Check the institution or team name at the top of the page before you start. Each workspace (also called a *tenant*) has its own members, permissions and jobs. If you are waiting for an account, you can still explore the owner and member views in the [illustrated tour](index.html).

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

A **model** learns from examples. An **annotation** records a reference answer, such as a box drawn around a cell. A **mask** marks a region pixel by pixel on an image of the same size as the original. You can try segmentation and counting in the portal. The research benchmark also tests whole-image classification.

## 3. Try a counting decision

1. Open **Practice workshop** from the institution header and choose the counting exercise. Read the reference count.
2. Change the confidence threshold. This is the minimum score a detection needs to be counted. Compare which objects disappear when you raise it.
3. Count missed objects and extra detections separately. Suppose there are **10** reference cells and the detector finds **9** objects, including one piece of debris. It found **8** real cells, missed **2** and counted **1** extra object. A total close to ten can hide mistakes.

## 4. Ask the catalogue and check its evidence

Try “I want to count touching cells in 2D microscopy images. My annotations are boxes. Which models have been evaluated on similar images?” Open a cited study. Check what it counted, who annotated its images and whether another institution tested the model. An empty evidence field means that information still needs checking. The optional presenter can read the response aloud.

## Pick a challenge

**Can you get back to a perfect match?** In [Annotate an image](image-annotation.md), choose **Try a sample**. Paint one disc and export the mask as a PNG. Under **Compare two masks**, select that PNG. Dice starts at 1. Add one brushstroke on another disc and recalculate. The score drops. What happens if you undo that stroke and recalculate?

**What does 0.512 mean?** Search for `unet` in the [segmentation catalogue](knowledge.md#compare-results-from-the-same-study). Find U-Net in the CVC-ColonDB results. The mean Dice is 0.512. Which heading explains the other score, 0.444? Check [Table 2 of the paper](https://arxiv.org/pdf/2006.11392v4#page=7).

**Is the training set ready?** In the catalogue, download and attach the [fictional profile](knowledge.md#profile-the-input-data-on-site). Select **Segmentation**, then **Check profile without searching**. Only one of two training images has a mask. What else can’t you check without the validation patient’s pseudonym?

**Who can invite a colleague?** Switch from **Hospital** to **University** in the [illustrated tour](index.html). Camille manages invitations at Horizon. What can she still explore as a member at Valmont?

## Where to go next

- **Researcher or analyst** — [prepare an image and a mask](workshop.md), [interpret model evidence](knowledge.md), or [compare results over time](benchmark.md).
- **Workspace owner** — [manage the team and job queue](workshop.md), then [plan a study with another hospital](federation.md).
- **Hospital IT team** — [install the service](hospital-installation.md), [inspect the service map](architecture.md) and [configure encrypted aggregation](secure-aggregation.md).
