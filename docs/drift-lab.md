# Imaging labs 1–8

**English** · [Français](fr/drift-lab.md) · [Nederlands](nl/drift-lab.md) · [Deutsch](de/drift-lab.md)

[Open the 32 labs](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/swap) or open `docs/drift-lab.html` in your local copy of the project to work offline. Enable JavaScript, try a setting and select **Check**. Switching languages keeps your work. Download a Markdown notebook of your completed labs before reloading the page, which clears your answers.

You can start with any lab. [Compare three planes of a microscopy image](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/planes) or explore the [guide to labs 9–16](more-labs.md). All four sets share one notebook. [Labs 17–24](advanced-labs.md) · [Labs 25–32](audit-labs.md)

The browser uses results calculated in advance. You can also run the commands below from `imaging/` with `uv`. The first run may download dependencies. `drift_demo` compares synthetic images and masks. `practicals` uses [public examples and annotations](practical-data/SOURCES.txt) for labs 3, 7 and 8. The detections, shifts and duplicate copies are simulated. No patient data, trained model or hospital account is needed.

Read each arrow from the reference period to the current period. `S/*` covers the whole site. `S/A` and `S/B` are individual cameras. Dice measures mask overlap, with 1 for perfect agreement and 0 for no overlap on a positive image.

## 1. Which camera needs a review?

The site’s Dice stays at 0.5. Compare the site with cameras A and B. Select the camera that loses a full Dice point and set the allowed drop so that only this camera triggers a review.

| Device | Intensity | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0.5 → 0.5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

> **Optional experiment**
>
> Set the limit to 1. Does reaching the limit trigger a review?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

<details>
<summary>Show the solution</summary>

Choose A and allow a drop strictly below 1. A falls from 1 to 0 while B rises from 0 to 1. The two changes cancel out in the site average. A limit of 1 allows the full drop.

</details>

## 2. Restore the contrast

[Adjust the intensity of each half](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/contrast). Aim for a mean of 60 and a contrast of 50. Watch what happens to the mean when you move the two values equally far in opposite directions.

> **Optional experiment**
>
> Try 50 and 70. Compare the image with the reference.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Show the solution</summary>

Set the darker half to 10 and the brighter half to 110. Both are 50 units from the mean. With 50 and 70 the mean stays at 60 and the contrast falls to 10.

</details>

## 3. Can the count be right when the boxes are wrong?

[Inspect the BBBC039 microscopy image](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/false-alarm). A simulated detector draws boxes around nuclei. Try confidence cutoffs of 0.4, 0.6 and 0.8 and use the checkbox to exclude a confirmed artifact. Find all 12 annotated nuclei with no extra boxes.

> **Optional experiment**
>
> At 0.6, leave the artifact in. Compare the solid boxes with the dashed annotations, especially the pair at the lower left.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
uv run --locked --only-group demo python -m benchmarks.practicals nuclei
```

<details>
<summary>Show the solution</summary>

Use 0.4 and exclude the artifact. The last nucleus scores 0.45 and the false detection scores 0.65. At 0.6 one miss and one extra box still give a count of 12. The synthetic `drift_demo` example measures a different error. Its `false_alarm` rises from 0 to 1 when a mark appears on a negative image.

</details>

## 4. Trace the camera identifiers

[Assign each identifier to a period](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/replacement) using the two rows in the report. Keep the histories separate.

> **Optional experiment**
>
> Read just the site row. Can it tell you which identifier disappeared?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Show the solution</summary>

Assign `S/old` to the reference period and `S/new` to the current one. The site has a score in both periods. Check the inventory and aliases before concluding that anyone replaced a camera.

</details>

## 5. Set the false alarm rate

[Set the number of negative images](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/missing) with and without a false alarm. Aim for four negatives in total and a false alarm rate of 25%.

> **Optional experiment**
>
> Set both counts to zero. Then add one negative image without an alarm.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Show the solution</summary>

Use three negatives without an alarm and one with an alarm. The rate is 1/4. Without negatives the rate is undefined (`null`). One clean negative gives 0%. The synthetic report shows these two states in reverse order.

</details>

## 6. Give each person equal weight

[Assign the three images to P1 or P2](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/weights). Assign two to P1 and one to P2. Aim for a mean of 50 across people.

> **Optional experiment**
>
> Move the image at 30 to P2. Which average stays unchanged?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Show the solution</summary>

Assign 10 and 30 to P1 and 80 to P2. The two personal means are 20 and 80, so their average is 50. The average across images stays at 40 however you group them.

</details>

## 7. Shift a crack and a patch of sky

[Slide both predicted masks to the right](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/disjoint) over the NCCD-PF cracks and the SkyFinder sky. Find the smallest whole-pixel shift that takes Dice below 0.5 for the cracks while keeping it above 0.95 for the sky. The shift fills the empty columns on the left with zeros and clips the right edge.

> **Optional experiment**
>
> Compare shifts of one and two pixels. Which region loses more of its overlap?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
uv run --locked --only-group demo python -m benchmarks.practicals masks
```

<details>
<summary>Show the solution</summary>

Two pixels give about 0.365 for the thin cracks and 0.996 for the broad area of sky. At one pixel the cracks still score 0.682. In the synthetic example a mask covering the wrong half misses the entire target, so `no_overlap` reaches 1.

</details>

## 8. Spot a disguised copy

[Compare four versions of a handwritten 3](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/stable) with the training image from UCI. First select the copy flagged only by the orientation check. Then choose the held-out digit that passes all three checks.

> **Optional experiment**
>
> Compare the exact copy `A.png` with `B.bmp`, saved in another format. Watch the file and pixel checks.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
uv run --locked --only-group demo python -m benchmarks.practicals digits
```

<details>
<summary>Show the solution</summary>

Choose the mirror image `C.png` first, then `D.png`, the handwritten 3 from the test set. Re-encoding changes the file while preserving the pixels. Mirroring changes their positions. The synthetic example shows why position matters even when intensity, contrast and Dice stay constant.

</details>

## Try setting the review limit yourself

Run these two commands separately. A loses one full Dice point. The first command accepts equality and exits with code `0`. The second prints its report, then exits with code `3` for review. Look at `review.outside_limits` on `S/A`. The limits are teaching examples.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

See [how the demo generates synthetic images](https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/drift_demo.py). In a local copy of the project, open `imaging/benchmarks/drift_demo.py`.

If you change a synthetic scenario, rebuild `docs/drift-data.js` from `imaging/` with `uv run --locked --only-group demo python -m benchmarks.drift_lab`. The test in `test_drift_demo.py` compares the regenerated data with the file the browser reads. To regenerate the practical examples from the bundled public files, run `uv run --locked --only-group demo python -m benchmarks.practicals rebuild`.

[Try the portal challenges](first-visit.md) · [Use your own local manifests](knowledge.md) · [Back to the guides](README.md)
