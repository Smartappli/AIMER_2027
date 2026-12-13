# Can a stable score hide a problem?

**English** · [Français](fr/drift-lab.md) · [Nederlands](nl/drift-lab.md) · [Deutsch](de/drift-lab.md)

Two cameras share a dashboard. The hospital’s Dice score has stayed at 0.5. You have time to check one camera before the next session. Which would you choose?

[Try the eight puzzles in your browser](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/swap). Pick one of three answers to see the explanation. You can switch languages without losing your answers. Reloading the page clears them.

To play offline, open `docs/drift-lab.html` from your local copy of the project in a browser with JavaScript enabled, then choose your language. The quiz uses results that Python calculated in advance from synthetic images.

Choose **Images and masks** to compare the annotation with the prediction. In exercise 7, find the two masks of equal size that do not overlap.

To reproduce the results, run the commands below from `imaging/` with `uv` installed. The first run may download the workshop dependencies. Each command creates tiny images and masks in a temporary directory, runs the local comparison and removes the files. The predictions are scripted. No patient data, trained model or hospital account is needed. The `demo` group loads only the image readers and numerical tools these exercises use.

Read each arrow from the reference period to the current period. `S/*` is the whole site. `S/A` and `S/B` are its devices. `no_overlap` counts the fraction of positive cases missed completely. `false_alarm` gives the fraction of negative cases with a positive prediction. `null` means there were no eligible cases. The preview rounds the numbers.

## 1. Which camera should you check first?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

| Device | Intensity | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0.5 → 0.5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

<details>
<summary>Check your answer</summary>

Start with A. Its Dice falls from 1 to 0 while B improves from 0 to 1. Intensity rises from 30 to 70 on A and falls by the same amount on B. The site averages hide both changes. Check the acquisition settings before drawing a conclusion about the cause.

</details>

## 2. Two photographs, the same brightness

The same scene looks washed out. Its darkest and brightest pixels were 10 and 110. Now they are 50 and 70. [Which column will change?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/contrast)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Check your answer</summary>

Both images average 60. The contrast drops from 50 to 10. Dice stays at 1 in this example.

</details>

## 3. A perfect Dice score. Any false alarms?

You have one positive image and one negative image. The positive mask is still perfect, but a new mark appears on the negative image. [Which number will tell you?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/false-alarm)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
```

<details>
<summary>Check your answer</summary>

Yes. The one positive case is segmented perfectly in both periods. On the negative case a new region appears, so `false_alarm` moves from 0 to 1. The positive-case Dice cannot tell you that.

</details>

## 4. Where did the old camera go?

The team changed a camera between sessions. [Should you join the two rows to get a longer history?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/replacement)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Check your answer</summary>

The site still has a score, but `S/old` appears only in the reference period and `S/new` only in the current one. Check the equipment list and aliases before interpreting a trend.

</details>

## 5. Did false alarms disappear?

There was one negative case last time and none this time. [How should the second false alarm rate be displayed?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/missing)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Check your answer</summary>

`0->null` means the second period has no negative cases. You would need some before you could tell whether the false alarm rate changed.

</details>

## 6. Three images, two people. Is the mean 40 or 50?

One person contributed images at intensities 10 and 30. A second person contributed one at 80. [How would you keep the first person from counting twice?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/weights)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Check your answer</summary>

The first person has images with intensities 10 and 30 on two devices. The second has one at 80. Giving each person equal weight yields (20 + 80) / 2 = 50. Counting images instead would give 40.

</details>

## 7. A mask covers the wrong half

Only one half of an image is positive. [Would a prediction covering the other half beat one covering the entire image?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/disjoint)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
```

<details>
<summary>Check your answer</summary>

The first prediction covers the entire image when only half is positive. Its Dice is 2/3. The next mask covers exactly half, but on the wrong side. Dice falls to 0 and `no_overlap` reaches 1.

</details>

## 8. Can two different pictures look stable?

Slide the bright region and its mask together, keeping the pixel values. [Which of the five measures will change?](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/stable)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
```

<details>
<summary>Check your answer</summary>

Both halves have moved. Intensity stays at 60, contrast at 20 and Dice at 1. These summaries do not encode position. Inspect the images as well.

</details>

## Try setting the review limit yourself

Run these two commands separately. A loses one full Dice point. The first command accepts equality and exits with code `0`. The second prints its report, then exits with code `3` for review. Look at `review.outside_limits` on `S/A`. The limits are teaching examples.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

You can run these examples again from the [demo source](../imaging/benchmarks/drift_demo.py).

If you change a scenario, rebuild `docs/drift-data.js` from `imaging/` with `uv run --locked --only-group demo python -m benchmarks.drift_lab`. The test in `test_drift_demo.py` regenerates the data and compares it with the file the quiz reads.

[Try the portal challenges](first-visit.md) · [Use your own local manifests](knowledge.md) · [Back to the guides](README.md)
