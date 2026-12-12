# Draw a mask, segment a region and count objects

**English** · [Français](fr/image-annotation.md) · [Nederlands](nl/image-annotation.md) · [Deutsch](de/image-annotation.md)

Use a mask to mark the pixels that belong to a region. Use one box per object to record what should be counted. You can create both annotations for the same image. Sign in to the workspace that owns the study, then open **Annotate an image** from the dashboard. Workspace owners can also open the editor from **Imaging workshop**.

**Review a mask edge.** Move **Mask opacity** between 0% and 100% to inspect the image beneath an accepted mask. The yellow region proposal and the counting boxes keep their own display settings. Each new image starts at 52%. The PNG export always uses the mask pixels. [napari label layer controls](https://napari.org/stable/howtos/layers/labels.html#controls)

```mermaid
flowchart TD
    I["Open one image on this device"]
    I --> B["Trace a region with the brush"]
    I --> S["Click a seed inside the region"]
    S --> T["Adjust tolerance and inspect the yellow preview"]
    T --> A["Accept it or choose another seed"]
    A --> M["Review and export the mask as PNG"]
    B --> M
    I --> C["Draw one box per object"]
    C --> Y["Export counting boxes as YOLO text"]
```

## Compare two masks on the same image

With your image and working mask open, expand **Compare two masks** and select a second opaque grayscale PNG of the same dimensions. Check that both masks belong to the same image and orientation. The comparison uses the working mask as it would be exported and each positive grayscale pixel in the second mask. It counts foreground pixels in each mask, in both masks and in just one mask. After editing the working mask, choose **Recalculate comparison**. Opening a new image clears the comparison.

For a 16-bit mask, apply the foreground rule at the original depth and save a PNG with 8-bit values 0 and 255 before opening or comparing it. Conversion to 8 bits before binarization can round small positive labels to zero.

Dice equals twice the number of shared foreground pixels divided by the sum of the two foreground counts. For two masks of two pixels each with one shared pixel, Dice is 0.5. If both masks are empty, the denominator is zero and the editor shows the result as undefined. Dice measures overlap on this grid. Interpreting a disagreement requires reviewing the source image and the annotation instructions. The displayed Dice uses up to three decimals. The signs < and > distinguish a small positive overlap from zero and a near-perfect overlap from one. [ITK, LabelOverlapMeasuresImageFilter](https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1LabelOverlapMeasuresImageFilter.html) · [Maier-Hein et al., Metrics Reloaded, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/)

A Dice of zero has two possible readings here. One mask may be empty, or both may mark regions that share no pixels. The message above the counts distinguishes them using the original pixel counts. For a batch, only the second situation contributes a zero to the overlap among pairs where both readers marked a region.

## Measure agreement between two independent readers

Fix the cases and instructions before either reader starts. Give both readers the same images and keep their files separate until both have finished. Record their experience, any assistance and how disagreements will be resolved. Keep the two original masks. Create `readings.json` in a private study directory outside the repository with one row per planned case and the same patient code for repeated examinations. Set `independent` to `true` only if the two readings were independent.

```json
{"readers":{"a":"R1","b":"R2"},"independent":true,"cases":[{"patient":"P1","image":"image.png","a":"a.png","b":"b.png"}]}
```

Run these commands from the repository root. Replace `/private/study` with that directory. Image and mask paths are relative to the manifest. Choose a new report filename to avoid overwriting an earlier result.

```sh
cd imaging
uv run --locked --no-dev python -m workshop_ml.reader_agreement "/private/study/readings.json" > "/private/study/agreement.json"
```

Use 0/1 or 0/255 masks on the original grid. An empty mask records an explicit absence. Use `null` for a missing reading. The report counts incomplete pairs separately. It compares presence per complete case and averages Dice per patient only for cases where both masks contain foreground. Add `--by-case` for local review in manifest order. Keep the files on site. [Method and limitations in French](plans/validation-scientifique.fr.md#accord-entre-deux-lecteurs)

## Exercise with three artificial objects

1. Choose **Try a sample**. You should see three light discs with darker centres on a dark background. The sample is 192 × 128 pixels. Decide whether the centre belongs to the object before drawing. Use the same rule for all three discs.
2. Select the connected-region tool and click inside the light ring of the first disc. Set the tolerance to **0** to see only connected pixels with exactly the brightness of the starting pixel. Raise it to **255** to see the whole field. Then choose a value that follows the ring. The number beside the preview gives the selected area in pixels.
3. Accept the yellow proposal. The accepted mask appears in teal. Add an omitted centre with the brush or a second seed. If the selection crosses a boundary, discard it or lower the tolerance before accepting. Use the eraser or **Undo last edit** to correct an accepted region.
4. Switch to boxes and drag a tight rectangle around each disc. The counter should read **3**. Each box represents one object, even if it overlaps another box. A mask alone cannot distinguish two touching instances.
5. Export the sample image, the mask and the boxes. Save the original under `images/sample.png`, the mask under `masks/sample.png` and the boxes under `labels/sample.txt`. Reopen the original and load the exported mask. Its edges should align with the same discs.

## Using your own images

The editor opens single-frame PNG files up to 4096 pixels per side and 80 MiB per file. A mask must have the same dimensions, be opaque and contain grayscale pixels. Exported masks use black (0) for background and white (255) for foreground, at the original resolution. The editor runs locally in the browser. Closing the tab ends the session. Use your institution’s approved storage for exports and review the browser’s download location beforehand.

On an authorized workstation, an operator can convert a single DICOM slice or a supported TIFF to PNG. Run this from the repository root in the locked imaging environment. For a NIfTI volume, use `--plane 3` for the fourth slice. Use a new output filename and an approved private directory.

```sh
cd imaging
uv run --locked python -m workshop_ml.annotation_image /private/slice.dcm /private/slice.png
```

Conversion preserves the pixel grid of the selected plane and produces an 8-bit RGB preview. For higher bit depths the workshop uses percentile scaling. Physical spacing, volume geometry and original intensity units stay in the source. Keep a record of the source, plane and study window. Review burned-in text before sharing any PNG. Use the exported PNG pair for 2D training.

## How to interpret an annotation

The mask retains each stroke’s pixels when you switch tools or undo a later stroke. A brush or eraser can partly cover a pixel at its edge. The editor redraws the initial dab and each segment in the original order to reproduce that coverage. [W3C, pixel compositing](https://www.w3.org/TR/compositing-1/#porterduffcompositingoperators)

- **Brush or connected region?** Use a brush for an irregular boundary or similarly coloured neighbouring tissue. The assisted tool compares the brightness of each pixel to the starting pixel and follows up/down/left/right neighbours. The result depends on the seed, the brightness values in the source PNG and the tolerance. Review each boundary before using it as a training label.
- **Mouse or touch.** Choose **Box an object by clicking or tapping two corners**. Click or tap the first corner and then the opposite corner. To start over after the first corner, choose **Cancel this box** or press Escape.
- **Keyboard** — focus the canvas with Tab, move one pixel using the arrows and press Space to paint, erase or pick a seed. In box mode, mark the first and opposite corners with Space.
- **Counting format** — each YOLO row is `class x_center y_center width height`, normalized to the image dimensions. All boxes use class `0`; an empty file means zero annotated objects. Include this class in your dataset’s label list. Keep the image, mask and boxes in separate directories. [Prepare a training dataset](federation.md) · [Evaluate a result](model-validation.md)

## Resume counting annotations

Open the same PNG, then choose **Open YOLO counting boxes** and its label file (up to 8 MiB). Each accepted row becomes one box on the current image. Check the image and filename together because the text file contains no image identifier. Import replaces all boxes in one undoable edit and preserves the mask. An empty file clears the boxes. If a row is invalid, the editor shows its line number and keeps the existing boxes.

Coordinates use the Ultralytics detection format. This editor supports the single counting class `0` and keeps the original normalized coordinates of imported boxes when you export them again. [Ultralytics detection dataset format](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

## Correct one counting box

Enter the box number in export order, starting at 1. The selected box has a dashed black and white outline, drawn over any overlapping boxes. Choose **Remove selected box** to remove that row. **Undo last edit** restores it at its original position. The other boxes keep their coordinates and order. The mask is edited separately. CVAT also provides a remove action for individual objects in its sidebar. [CVAT objects sidebar](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)
