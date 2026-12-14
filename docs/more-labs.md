# Hands-on labs 9–16

**English** · [Français](fr/more-labs.md) · [Nederlands](nl/more-labs.md) · [Deutsch](de/more-labs.md)

Start anywhere below or return to [labs 1–8](drift-lab.md). To work offline, open `docs/drift-lab.html` in a local copy of the project with JavaScript enabled. Change a setting, watch the result and press **Check**. You can open **Worked solution** without earning credit. Before reloading the page, choose **Save my notebook** to keep a Markdown record of the labs you completed across all four sets.

[Labs 17–24](advanced-labs.md) · [Labs 25–32](audit-labs.md) · Can you find the penguin without searching for its name?

The browser uses measurements computed from the bundled samples. To reproduce them, run the command under each lab from `imaging/`. The first run may need an internet connection to install dependencies with `uv`.

## 9. Which slice has the most bright pixels?

[Explore three depths in cells3d](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/planes). Pick a slice before you read the counter. Each view shows the same 256 × 256 field at a different depth. All three share one brightness scale. Which has the most pixels with a displayed intensity of at least 128?

```sh
uv run --locked --only-group demo python -m benchmarks.practicals planes
```

<details>
<summary>Worked solution</summary>

Choose **plane 1**, at depth 34 in the original stack. It has 21,734 bright pixels. Move to plane 2 and the count drops to 8,547. Plane 0 has 7,057. A few exceptionally bright spots can easily draw your eye away from a larger bright area.

</details>

## 10. Keep a galaxy in view

[Tile Hubble’s image of IC 1776](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/tiles). The solid rectangle marks the region you want to examine in a single tile. Each full tile measures 704 × 704 pixels. Find the smallest available overlap that keeps the whole rectangle in view.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals tiles
```

<details>
<summary>Worked solution</summary>

Set the overlap to **96 pixels**. The second tile starts at column 704 − 96 = 608, exactly where the rectangle begins. Try 48 instead. The tile then starts at 656, so it loses the first 48 columns of the region. This setting depends on where the region falls in this image.

</details>

## 11. When does a detection stop counting?

[Move the box around the coffee cup](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/boxes). The dashed box is a teaching reference. Move the simulated detection to the right in ten-pixel steps. Find the largest shift that passes an intersection over union (IoU) threshold of 0.50 and fails at 0.75.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals boxes
```

<details>
<summary>Worked solution</summary>

Stop at **80 pixels**. Both boxes are 240 pixels wide and have the same height. The intersection is 160 pixels wide and the union spans 320 pixels. Their ratio is exactly 0.50, which counts as a match at that threshold. Move another ten pixels and neither threshold accepts the box.

</details>

## 12. Find the one disputed tile

[Compare two rules on a horse silhouette](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/agreement). Rule A calls a tile positive when at least 20% of it is black. Set the threshold for B so the rules disagree exactly once. Can you spot the disputed tile before looking at Cohen’s κ?

```sh
uv run --locked --only-group demo python -m benchmarks.practicals agreement
```

<details>
<summary>Worked solution</summary>

Choose **30%**. Tile 10 is about 28.7% black. Only A marks it positive. The two rules agree on 15 of 16 tiles, with κ ≈ 0.871. At 20% the rules coincide by construction. These simulated readings illustrate agreement without establishing which labels are correct.

</details>

## 13. Can a fully labelled set still be incomplete?

[Repair a small UCI Image Segmentation sample](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/coverage). Each swatch shows the mean colour of one 3 × 3 region. The source supplies features and class labels. We have taken out one label and one example. Restore the label first and inspect the class counts.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals coverage
```

<details>
<summary>Worked solution</summary>

**Restore “window” and add the labelled “grass” example.** After the first step, all six images have a label, yet the grass count remains zero. After both steps all seven classes appear. Undo the first step to see how adding a class can still leave an image unlabelled.

</details>

## 14. Balance two participating sites

[Simulate a federation with Palmer Penguins](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/federated). Treat each island as a site and each record as one observation. Withdraw one site. Compare the remaining shares before and after capping the weights. Can you make them equal without changing the source counts?

```sh
uv run --locked --only-group demo python -m benchmarks.practicals federated
```

<details>
<summary>Worked solution</summary>

For example, **withdraw Biscoe and enable the cap**. Dream has 124 records and Torgersen has 52. Each site’s weight is capped at the other active site’s count. Both weights become 52, giving each site 50%. Restore Biscoe. With all three sites active, the largest count is 168, below the other two combined (176). This exercise changes weights only.

</details>

## 15. When do two alerts trigger quarantine?

[Compare three Beijing monitoring stations](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/quorum). Use PM₂.₅ observations at midnight on 1 March 2013. The simulation predicts 4 µg/m³ everywhere. A site votes for quarantine only when its absolute error exceeds the tolerance. Find the largest whole-number tolerance with exactly two alerts, then set the required vote count.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals quorum
```

<details>
<summary>Worked solution</summary>

Set **tolerance to 1 and quorum to 2**. The observations at Changping, Gucheng and Dongsi are 3, 6 and 9. Their errors are 1, 2 and 5. Only Gucheng and Dongsi raise alerts. Increase the quorum to 3 and the same two votes no longer trigger quarantine. This is a model review exercise with a fictional forecast.

</details>

## 16. Check a query before it leaves the workshop

[Choose terms for a microscopy image](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/topic). Describe the task of segmenting cell nuclei using the three English terms in the public vocabulary. Watch the difference between the selected text and the public query. The entire check runs locally.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals topic
```

<details>
<summary>Worked solution</summary>

Select **microscopy**, **nuclei** and **segmentation**. Clear **ALPHA_17**. Add this fictional internal code again and the entire public query is blocked. The vocabulary check demonstrates one publishing safeguard. No text or image is sent.

</details>

## Where the samples came from

Each source note records the licence, the original data and how the workshop prepared the sample.

- [Allen Institute cells3d and ESA/Hubble’s IC 1776](practical-data/views/SOURCES.txt)
- [Coffee and horse images from scikit-image](practical-data/review/SOURCES.txt)
- [UCI Image Segmentation and Palmer Penguins](practical-data/partitions/SOURCES.txt)
- [Beijing Multi-Site Air Quality and the CellProfiler microscopy field](practical-data/decisions/SOURCES.txt)
