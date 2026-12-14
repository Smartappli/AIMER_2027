# Labs 25–32 · Check the result before you trust it

**English** · [Français](fr/audit-labs.md) · [Nederlands](nl/audit-labs.md) · [Deutsch](de/audit-labs.md)

[Labs 1–8](drift-lab.md) · [Labs 9–16](more-labs.md) · [Labs 17–24](advanced-labs.md)

Pick any lab. Use the table to make a prediction, then unfold the solution. To try the controls and save a notebook, open the interactive lab with JavaScript enabled. You can also open `docs/drift-lab.html` offline.

The tables use small public samples. We created the boxes, simulated errors and example claims for these labs. Each command runs from `imaging/` and reads the bundled data. On first use, `uv` may download dependencies.

## 25. Three coins, four detections

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/stitch)

A simulated detector sees the middle coin twice in this photograph of coins from Pompeii. Find the highest available IoU threshold that still counts each coin once.

> The two middle boxes have equal heights. Their intersection is 38 pixels wide and their union spans 56 pixels. At or above the threshold, the workshop keeps the higher scoring detection.

![Three coins from Pompeii](practical-data/audit/coins.png)

| IoU threshold | Boxes kept |
| --- | --- |
| 0.4 | 3 |
| 0.6 | 3 |
| 0.8 | 4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals stitch
```

<details>
<summary>Worked solution</summary>

Choose 0.6. The ratio 38/56 is about 0.679. The two middle boxes from separate tiles merge at both 0.4 and 0.6. At 0.8 all four boxes survive.

The tiles start at columns 0 and 52. The detection scoring 0.95 wins over the one scoring 0.80. The workshop compares detections of the same class from different tiles. Two neighbours seen on a single tile stay separate.

</details>

## 26. Keep the eagle in its box after cropping

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/crop)

The eagle’s box runs from (110, 81) to (197, 302). A 160 × 250 pixel crop begins at (80, 60). What should you subtract to keep the box in the same position on the bird?

> The upper left corner of the crop becomes (0, 0). Apply the same translation to both corners of the box.

![Eagle on a perch](practical-data/audit/eagle.png)

| Subtract from x (px) | Subtract from y (px) | Local box |
| --- | --- | --- |
| 0 | 0 | (110, 81) → (197, 302) |
| 0 | 60 | (110, 21) → (197, 242) |
| 60 | 0 | (50, 81) → (137, 302) |
| 60 | 60 | (50, 21) → (137, 242) |
| 80 | 0 | (30, 81) → (117, 302) |
| 80 | 60 | (30, 21) → (117, 242) |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals crop
```

<details>
<summary>Worked solution</summary>

Subtract 80 from x and 60 from y. The box now runs from (30, 21) to (117, 242). Subtracting 60 on both axes also keeps it inside the crop, but places it 20 pixels too far to the right.

The workshop checks the bounds and order of the coordinates. This lab also checks the position against the original box. The displayed error adds the absolute offsets along both axes.

</details>

## 27. Can a better Dice score hide a missing digit?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/paired)

The six Semeion digits have a baseline mean Dice of 0.7809. Choose the variant that improves the mean while retaining at least one pixel of overlap with every original digit.

> Compare the strips one digit at a time. An empty prediction for one digit can be easy to miss in a mean.

![Original digits](practical-data/audit/digits.png)

| Variant | Mean Dice | Digits losing all overlap |
| --- | --- | --- |
| A | 0.8333 | 1 |
| B | 0.8064 | 0 |
| C | 0.6552 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals paired
```

<details>
<summary>Worked solution</summary>

Choose B. Mean Dice rises to 0.8064 and all six digits retain some overlap. A scores 0.8333 but erases the zero. C keeps all six digits with a mean below baseline.

The original ink defines the reference masks. We erase every third column starting with the first for the baseline and the second for B. C erases every other column. Each digit counts once in the paired comparison. All deletions are simulated.

</details>

## 28. What does a Landsat patch label describe?

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/target)

Each 3 × 3 patch has four spectral bands and just one label for its centre pixel. Select the task these annotations support and the band with the largest centre value in the first patch.

> A land cover code at the centre tells you neither the outline nor the number of objects in a patch. Compare the four centre values.

| Band | Centre pixel |
| --- | --- |
| 1 | 92 |
| 2 | 112 |
| 3 | 118 |
| 4 | 85 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals target
```

<details>
<summary>Worked solution</summary>

Choose classification and band 3. Its centre value is 118, compared with 92, 112 and 85 in the other bands. Each of the six patches has a target class.

Attributes 17 to 20 in each row describe the centre. The profile check identifies the available type of annotation. It cannot infer the classes of the eight surrounding pixels or guarantee that a model accepts four bands.

</details>

## 29. Repair an incomplete seed delivery

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/balance)

Seeds contains 70 grains from each of three classes. A simulated omission leaves 70, 50 and 30. Restore as few rows of the third class as possible to bring the largest gap down to 8 percentage points or less.

> After each addition, recalculate the share of each class using the new total. Compare each share with one third.

| Rows restored | Class counts | Largest gap (points) |
| --- | --- | --- |
| 0 | 70 / 50 / 30 | 13.3333 |
| 10 | 70 / 50 / 40 | 10.4167 |
| 20 | 70 / 50 / 50 | 7.8431 |
| 30 | 70 / 50 / 60 | 5.5556 |
| 40 | 70 / 50 / 70 | 7.0175 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals balance
```

<details>
<summary>Worked solution</summary>

Restore 20 rows. With 70, 50 and 50 grains, the first class accounts for 70/170 of the batch. Its gap from one third is about 7.84 points. Restoring 10 rows still leaves a gap of 10.42 points.

Now try 30 and then 40. The gap rises again because the second class remains underrepresented. We chose the 8 point threshold for this exercise. A change in class proportions alone cannot establish data poisoning.

</details>

## 30. Preserve precision before encryption

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/fixed)

Divide the three Airfoil levels of 126.201, 125.201 and 125.951 dB by the same number. Find the divisor that keeps values within −32 to 32 and the maximum reconstruction error below 1 µdB.

> The encoder multiplies by 2²⁰ and rounds to the nearest integer. After decoding, restore the original units before measuring the error.

| Divisor | Maximum after division | Maximum error (µdB) |
| --- | --- | --- |
| 1 | 126.201 | Out of range |
| 2 | 63.1005 | Out of range |
| 4 | 31.55025 | 0.2136 |
| 8 | 15.77512 | 3.6011 |
| 16 | 7.88756 | 4.0283 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals fixed
```

<details>
<summary>Worked solution</summary>

Divide by 4. The maximum drops to 31.55025 and the largest error is about 0.2136 µdB. A divisor of 2 leaves the values out of range. With 8 the error rises to 3.6011 µdB.

This exercise uses the fixed-point conversion that precedes encrypted aggregation. The sound levels serve as numerical examples. The lab performs no encryption or acoustic averaging.

</details>

## 31. The right number in the wrong column

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/cell)

At midnight on 1 January 2011, Bike Sharing records 13 rentals by registered users. Find the cell that supports this statement. Count rows and columns from 1, including the headers.

> The number 13 appears twice. Check the hour on the left and the rider category at the top of the column.

| Hour | Casual | Registered | Total |
| --- | --- | --- | --- |
| 0 | 3 | 13 | 16 |
| 1 | 8 | 32 | 40 |
| 2 | 5 | 27 | 32 |
| 3 | 3 | 10 | 13 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals cell
```

<details>
<summary>Worked solution</summary>

Choose row 2, column 3. In row 5, column 4, the same number is the total number of rentals at 3 a.m. The check rejects that second cell.

The lab turns four CSV records into a grid and applies the workshop’s table check. It examines the value, headers and cell spans. It does not measure optical character recognition quality.

</details>

## 32. Back up a number in a summary

[Open the interactive lab](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/citation)

Find the fuel economy of the Chevrolet Chevelle Malibu in the Auto MPG records. Select a value in miles per gallon and an excerpt that identifies that record alone and contains the stated number.

> The Chevrolet and Plymouth records share several words and numbers. Read each proposed quote on its own.

| # | Source records |
| --- | --- |
| 1 | chevrolet chevelle malibu · 8 cyl · 18 mpg |
| 2 | buick skylark 320 · 8 cyl · 15 mpg |
| 3 | plymouth satellite · 8 cyl · 18 mpg |

| # | Excerpt |
| --- | --- |
| A | 8 cyl · 18 mpg |
| B | chevrolet chevelle malibu |
| C | malibu · 8 cyl · 18 mpg |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals citation
```

<details>
<summary>Worked solution</summary>

Choose C and 18 mpg. Excerpt A also occurs in the Plymouth record. B names the right car but omits the value. C connects the model to the number 18.

The excerpts are compact renderings of the data fields. The workshop checks whether the quoted passage is unique and contains the stated numbers. A reader still needs to check the full meaning of the claim. No generative model runs.

</details>

## Data and licences

[Credits, transformations and checksums](practical-data/audit/SOURCES.txt)

- 25 · [Coins](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.coins)
- 26 · [Eagle](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.eagle)
- 27 · [Semeion Handwritten Digit](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
- 28 · [Statlog (Landsat Satellite)](https://archive.ics.uci.edu/dataset/146/statlog+landsat+satellite)
- 29 · [Seeds](https://archive.ics.uci.edu/dataset/236/seeds)
- 30 · [Airfoil Self-Noise](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise)
- 31 · [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset)
- 32 · [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg)
