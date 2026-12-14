# Labs 17–24 · From image files to search results

**English** · [Français](fr/advanced-labs.md) · [Nederlands](nl/advanced-labs.md) · [Deutsch](de/advanced-labs.md)

[Labs 1–8](drift-lab.md) · [Labs 9–16](more-labs.md) · [Labs 25–32](audit-labs.md) · Can a better mean score hide an entire missing digit?

Pick any lab. Use the table to make a prediction, then unfold the solution. To try the controls and save a notebook, open the interactive lab with JavaScript enabled. You can also open `docs/drift-lab.html` offline.

The tables show results computed from public samples. The file settings, masks, data split and prediction rule were made for teaching. To repeat a calculation, run its command from `imaging/`. On first use, `uv` may download dependencies. The samples are included.

## 17. Recover the original greys in a DICOM image

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/polarity)

Each grey level L from the HRF sample was stored as 255 − L. Pick the polarity and offset that bring the mean absolute error down to zero.

> The workshop reader adds the offset first. With MONOCHROME1 it then reverses the sign. Follow a pixel that started at 38.

| Polarity | Offset | Grey levels | Mean absolute error |
| --- | --- | --- | --- |
| MONOCHROME2 | 0 | 126 … 217 | 56.3231 |
| MONOCHROME2 | -255 | -129 … -38 | 198.6797 |
| MONOCHROME1 | 0 | -217 … -126 | 255 |
| MONOCHROME1 | -255 | 38 … 129 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals polarity
```

<details>
<summary>Worked solution</summary>

Choose MONOCHROME1 and −255. The stored value is 217. Adding the offset gives −38 and changing the sign restores 38. The decoded image recovers the full original range of 38 to 129.

The DICOM file is made for this lab with a slope of 1. The preview clips values to the range 0–255. The error calculation retains negative values.

</details>

## 18. Does the mask fit if the dimensions match?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/geometry)

Both the mouse kidney image and its mask have 160 × 160 × 3 voxels. Adjust the x spacing and origin until the workshop can count the foreground voxels.

> The first voxel centre is at 0 µm and the last at 197.16 µm. How many gaps separate 160 centres?

| Spacing along x (µm) | Origin along x (µm) | Last centre (µm) |
| --- | --- | --- |
| 1.24 | 0 | 197.16 |
| 1.24 | 24.8 | 221.96 |
| 2.48 | 0 | 394.32 |
| 2.48 | 24.8 | 419.12 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals geometry
```

<details>
<summary>Worked solution</summary>

Set the origin to 0 µm and the spacing to 1.24 µm. The 159 gaps span 197.16 µm. The grids agree and the mask contains 8,695 foreground voxels across the three slices.

Now shift the origin by 24.8 µm. The dimensions stay the same but the last centre moves to 221.96 µm. The workshop withholds the count. The teaching mask selects intensities of at least 128.

</details>

## 19. Which patch makes Chelsea’s photo brighter when covered?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/occlusion)

Cover one of the nine patches in the cat photo. Try black and then the mean of each channel. Find the largest increase in mean image brightness.

> The drop is the original score minus the masked score. Look for the most negative value. Number the patches from left to right, one row at a time.

| Patch | Black | Channel means |
| --- | --- | --- |
| 1 | 0.05285 | 0.00262 |
| 2 | 0.04405 | -0.00617 |
| 3 | 0.04787 | -0.00236 |
| 4 | 0.04731 | -0.00292 |
| 5 | 0.0458 | -0.00443 |
| 6 | 0.04971 | -0.00052 |
| 7 | 0.05596 | 0.00573 |
| 8 | 0.0472 | -0.00303 |
| 9 | 0.0613 | 0.01107 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals occlusion
```

<details>
<summary>Worked solution</summary>

Fill patch 2, in the middle of the top row, with the channel means. The drop is about −0.0062. The fill brightens this dark area. Black gives a positive drop in all nine patches.

The score averages the RGB components scaled to the range 0–1. This exercise measures sensitivity to the fill colour. It uses no classifier.

</details>

## 20. Two masks have traded places

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/inventory)

Compare exports B and C with reference A. Each has the same number of white pixels across two retinal crops. Which export broke the image and mask pairs?

> Compare the pair fingerprints. Reversing row order leaves each pair intact.

| Export | White pixels | Pair fingerprint |
| --- | --- | --- |
| A | 23391 | a2c9ea15 |
| B | 23391 | a2c9ea15 |
| C | 23391 | a8a4a7f4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals inventory
```

<details>
<summary>Worked solution</summary>

Choose C. The masks for a and b have traded places. The fingerprint changes even though the total stays at 23,391 white pixels. B only reverses the rows and keeps the fingerprint of A.

The masks select pixels with a green component above 84. They have no anatomical meaning. Re-encoding files can also change the fingerprint. Inspect the pairs before drawing conclusions.

</details>

## 21. Eight records, four people and a data leak

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/subjects)

Assign the sitting records for participants 3 and 5. Keep four records per group and make sure nobody appears in both training and test data.

> Find each person’s walking record. A smartphone can record several activities for the same person.

| Participant | Activity | Group |
| --- | --- | --- |
| 1 | Walking | Training |
| 1 | Sitting | Training |
| 3 | Walking | Training |
| 3 | Sitting | ? |
| 5 | Walking | Test |
| 5 | Sitting | ? |
| 6 | Walking | Test |
| 6 | Sitting | Test |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals subjects
```

<details>
<summary>Worked solution</summary>

Put participant 3 in training and 5 in testing. Participants 1 and 3 stay together, as do 5 and 6. Swapping these assignments also gives four rows per group but leaves two people in both groups.

We made this split from eight participant–activity pairs in the UCI HAR training data alone. It says nothing about the published split.

</details>

## 22. How many flowers bring the interval below one millimetre?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/bootstrap)

Take the first 5, 10, 20 and 50 Setosa flowers in Iris. Find the smallest offered sample whose 95% bootstrap interval for mean petal length is narrower than 1 mm.

> Subtract the lower endpoint from the upper one. The first few flowers in the file may be more alike than the next few.

| Flowers | Mean length (mm) | 95% interval (mm) |
| --- | --- | --- |
| 5 | 14 | 13.4 … 14.6 |
| 10 | 14.5 | 13.9 … 15.2 |
| 20 | 14.35 | 13.74875 … 14.95 |
| 50 | 14.64 | 14.16 … 15.1 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals bootstrap
```

<details>
<summary>Worked solution</summary>

Choose 50 flowers. The mean is 14.64 mm and the interval runs from 14.16 to 15.10 mm, a width of 0.94 mm. Going from 5 to 10 flowers actually increases the width from 1.20 to 1.30 mm.

For each size, the workshop draws 2,000 samples of that size with replacement and takes the 2.5th and 97.5th percentiles of the means. The seed is 2027. We assume independent rows. These ordered subsets cannot establish a universal minimum sample size.

</details>

## 23. Can we compare the highest score?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/protocol)

A rule predicts class 3 if a wine’s flavonoid measurement times a factor falls below a threshold. Across the same 178 wines, find the report that preserves both reference identifiers.

> Compare the rule and protocol fingerprints separately. A change to either one breaks the match.

| Threshold × factor | Rule | Protocol | Correct predictions |
| --- | --- | --- | --- |
| Reference | 560da471 | 12a143cd | — |
| 1.5 × 1 | cde45a6a | 12a143cd | 165 |
| 1.5 × 2 | cde45a6a | 58c92062 | 156 |
| 2 × 1 | 560da471 | 12a143cd | 146 |
| 2 × 2 | 560da471 | 58c92062 | 166 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals protocol
```

<details>
<summary>Worked solution</summary>

Choose threshold 2 and factor 1. Both fingerprints match and 146 predictions are correct. A factor of 2 gives 166 correct at the same threshold but changes the protocol.

All four trials use the same rows. A teaching rule stands in for a trained model. The workshop checks the declared SHA-256 identifiers. Those declarations cannot establish how the predictions were computed.

</details>

## 24. Find the penguin without typing its name

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/search)

The index describes six animals from Zoo. Put the penguin first with a cosine similarity above 0.90. Names are excluded from the search.

> Start with feathers and aquatic. Which trait distinguishes the penguin from the duck in these records?

| Search terms | Top result | Cosine |
| --- | --- | --- |
| fins, aquatic | Bass | 0.839 |
| feathers, flies | Chicken | 0.964 |
| feathers, aquatic | Penguin | 0.839 |
| feathers, aquatic, predator | Penguin | 0.965 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals search
```

<details>
<summary>Worked solution</summary>

Choose feathers, aquatic, predator. The penguin ranks first with 0.965. The first two terms alone also put it first, but the score is only 0.839.

The controls use the traits recorded in English in the data. The workshop projects descriptions and queries into the same space and compares their directions. The score depends on the six indexed records and has no probability interpretation.

</details>

## Data and licences

[Credits, transformations and checksums](practical-data/fieldwork/SOURCES.txt)

- 17 · [HRF](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.microaneurysms)
- 18 · [Kidney](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.kidney)
- 19 · [Chelsea](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.chelsea)
- 20 · [Retina](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina)
- 21 · [UCI HAR](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones)
- 22 · [Iris](https://archive.ics.uci.edu/dataset/53/iris)
- 23 · [Wine](https://archive.ics.uci.edu/dataset/109/wine)
- 24 · [Zoo](https://archive.ics.uci.edu/dataset/111/zoo)
