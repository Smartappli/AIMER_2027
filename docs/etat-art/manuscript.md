# AIMER: Auditing the Reference Mean in Encrypted Federated Model Averaging

## Abstract

AIMER traces the difference between two federated model averages from site weighting through encrypted addition to a segmentation mask. In 27 synthetic rounds, all 442,368 opened coordinates matched the integer reference. All 147,456 parameters in nine further rounds were correctly rounded on storage. Across three training seeds, clear and encrypted averages with identical capped weights differed at zero to three thresholded pixels per 120 held-out Kvasir-SEG images. At an independent center, the two capped models flagged the same 115, 120 and 117 of 120 sampled negative frames across the three seeds. On 110 positive frames from 11 other patients, the first seed's capped models touched a lesion box on 93 frames. Their highest-scoring pixel fell in a box on 20 frames, compared with 19 for a fixed center point. The software makes it possible to test arithmetic, decision agreement and spatial localization on the same checkpoints.

**Keywords** Federated learning, secure aggregation, research software, numerical reproducibility, medical imaging

## 1. Which average should a hospital expect?

Consider a consortium in which one hospital contributes nearly all the examples. If the consortium gives that hospital at most half the total weight, a researcher checking the encrypted result against a conventional sample-weighted average may diagnose a numerical failure even when the cryptographic computation is exact. The choice of reference matters as soon as the sites disagree on a coordinate. It can go unnoticed in a balanced test.

Researchers already have software for choosing and deploying federated algorithms. FedLab exposes communication and optimization as configurable components (Zeng et al., 2023). FATE implements several forms of secure collaborative computation (Liu et al., 2021). FAMHE demonstrated multiparty encrypted analysis on survival and genome-wide association tasks (Froelicher et al., 2021). POSEIDON protects training and evaluation of a distributed neural network (Sav et al., 2021). In AIMER, local training takes place in clear at each hospital. The protected operation starts when locally trained models are combined. This gives rise to a specific question for the person releasing the result. Can a reviewer recover which mean an implementation was asked to compute, check the integer that was actually opened, and measure the extra storage needed when one more coordinate requires a second ciphertext? We give a runnable check for each quantity and carry the comparison through to predicted masks on held-out images.

## 2. From a local update to a released model

AIMER separates the hospital trainer, its evaluator and a coordinator. All three authorized evaluators can read the three candidate checkpoints in a private exchange and check the proposed aggregate. The coordinator receives encrypted contributions and combines them without access to that exchange. Opening the sum requires a share from each of the three evaluators. The release service checks the signed record and candidate digest before publication. This division matters for interpretation. An evaluator has access to material that the coordinator does not receive in cleartext. All three institutions must participate for this opening procedure to finish. Multiparty lattice protocols and their assumptions are described by Mouchet et al. (2021). We tested both the arithmetic within this workflow and the predictions obtained from the reloaded aggregate.

## 3. Reference values for a released parameter

Let nᵢ be the positive number of examples reported by site i, and let xᵢ denote one coordinate before quantization. Sample weighting in federated averaging gives a coefficient proportional to nᵢ (McMahan et al., 2017). AIMER instead assigns the integer weight wᵢ = min(nᵢ, Σⱼ≠ᵢ nⱼ). Write μₙ and μw for the real-valued means under the respective weights. Both are defined on exactly the same three coordinates.

With scale S = 2²⁰, site i encodes qᵢ = round-even(Sxᵢ). The BGV helper evaluates a sum of products by public integer weights, a shallow use of leveled homomorphic encryption (Brakerski et al., 2012). The primary test checks that the opened numerator equals Σᵢ wᵢqᵢ coordinate by coordinate. Before casting back to the model's parameter type, its normalized value differs from μw by at most 1/(2S), because the normalized weights are nonnegative and sum to one. The bound assumes representable inputs and an integer sum inside the centered plaintext interval. In the audited profile the largest permitted absolute numerator is 100,663,296,000,000, below the centered limit of 562,949,952,339,968. Comparing μw with μₙ before quantization measures the effect of site weighting in model-coordinate units. For the stored parameter we also compute the nearest representable binary32 value to the exact normalized sum, with ties rounded to even (Boldo et al., 2023).

## 4. A crossed experiment

The existing three-case fixture in AIMER varied the site counts together with the vector length. We crossed these factors so that the effect of either could be read while holding the other fixed. The lengths were 16,383, 16,384 and 16,385 coordinates. Each was tested under the three count profiles in Table 1. The deterministic inputs include positive and negative half steps, ties and values of magnitude 32. We repeated all nine conditions three times in a shuffled order, generating fresh collective key material for each round. Within each condition the input coordinates and public parameters are fixed. Each execution draws fresh cryptographic randomness. We used one Linux x86-64 host with CPU PyTorch 2.15.0, NumPy 2.5.5 and a Go helper compiled from revision 12c7045. No training examples or patient records entered this experiment.

In a separate experiment, we generated fresh keys once per condition and opened a new encrypted sum. We supplied the production exporter with the opened numerator and three synthetic candidate checkpoints, then reloaded the tensor from its safetensors file. For each coordinate, an independent rational calculation computed the nearest binary32 value to the exact mean of the quantized inputs. We compared the stored value with this reference and, separately, with the exact capped mean of the original inputs.

**Table 1.** Maximum absolute coordinate differences over the three lengths and three key generations per length. “Policy” compares the two means before rounding. “Rounding” compares the opened mean with the capped mean before rounding.

| Reported counts | Effective weights | Policy | Rounding |
| --- | --- | ---: | ---: |
| 1 / 1 / 1 | 1 / 1 / 1 | 0 | 2⁻²¹ |
| 1,000,000 / 1 / 2 | 3 / 1 / 2 | 1.843691 | 2⁻²¹ |
| 1,000,000 at each site | 1,000,000 at each site | 0 | 2⁻²¹ |

## 5. What the checks reveal

All 442,368 opened numerators agreed with an independently calculated integer reference. This count includes repeated coordinates under fresh keys. The ties in the fixture attained the half-step bound in every round. The larger difference in Table 1 has a direct explanation. With counts (1,000,000, 1, 2), the first site's share falls from 1,000,000/1,000,003 to one half. Its loss of influence matters wherever its coordinate differs from the weighted mean of the other two. Thus the observed 1.843691 depends jointly on the input values and the chosen cap. It is neither a universal error bound nor an estimate of a change in segmentation accuracy.

The nine saved checkpoints contained 147,456 coordinates. Every stored value matched the binary32 reference. Conversion changed the exact normalized value at 85,380 positions. Against the capped mean before input quantization, the largest error in the balanced conditions remained 2⁻²¹. In the imbalanced condition it reached 13/12 of that half step. At each of the three lengths, 322 positions exceeded the half step. The recurring positions reflect the shared synthetic fixture. A tolerance appropriate for the opened sum would therefore reject correctly stored parameters.

At 16,384 coordinates one ciphertext occupied 1,048,584 bytes. At 16,385 it occupied 2,097,160 bytes. A single opening share grew from 524,296 to 1,048,584 bytes. All three count profiles gave the same sizes. A site sizing a shared directory can inspect this boundary with `aimer-fhe profile 16385` before generating keys or loading a model. These are serialized file sizes. Key exchange, transport, replication and the time spent waiting for other hospitals require separate measurements.

## 6. Paired predictions on two endoscopy datasets

We held out the 120 validation images in the MediaEval split of Kvasir-SEG, a Norwegian collection with expert-reviewed polyp masks (Jha et al., 2020). Each held-out mask contained foreground. Of the 880 training images, 128 served to fit a shared U-Net (Ronneberger et al., 2015) with a ResNet-18 encoder (He et al., 2016) for two epochs. Three simulated sites then trained for one epoch each on disjoint sets of 528, 160 and 64 images. Each run comprised 128 shared and 264, 80 and 32 local AdamW updates, respectively. Seeds 41, 42 and 43 varied initialization and batch order while holding the split fixed. For each seed we aggregated the same 14,328,209 local parameters using raw counts in cleartext or capped weights (224, 160, 64) in cleartext and with BGV. The aggregates retained the shared normalization buffers. The local models used their own buffers. Inference used full frames resized to 96 × 96 pixels. A logit strictly above zero marked foreground.

**Table 2.** Mean image Dice on 120 Kvasir-SEG images and number of frames with a false alert among 120 reference-negative REAL-Colon frames, reported as Dice / alerts. Within a column all models saw the same test images.

| Model | Seed 41 | Seed 42 | Seed 43 |
| --- | ---: | ---: | ---: |
| Site A | 0.2533 / 70 | 0.3126 / 80 | 0.3196 / 83 |
| Site B | 0.3190 / 78 | 0.2324 / 95 | 0.0754 / 24 |
| Site C | 0.3350 / 90 | 0.3606 / 113 | 0.1830 / 82 |
| Clear sample-weighted | 0.3718 / 115 | 0.3246 / 120 | 0.3184 / 115 |
| Clear capped | 0.3855 / 115 | 0.3460 / 120 | 0.3832 / 117 |
| BGV capped | 0.3855 / 115 | 0.3460 / 120 | 0.3832 / 117 |

The two capped models disagreed on 0, 2 and 3 of 1,105,920 Kvasir-SEG pixels across the respective seeds. At seed 41 changing the cleartext weights changed 64,476 pixels. At seed 42 the site C model scored 0.3606 Dice, above the clear capped aggregate's 0.3460. Aggregation improved Dice on 52 images and reduced it on 68 relative to C. The split lacks patient identifiers for quantifying between-patient uncertainty.

At Nuovo Regina Margherita in Rome we used all 15 procedures in REAL-Colon cohort 002 (Biffi et al., 2024). We sampled 30 frames across the central 80% of each of four procedures with no recorded lesions and verified that all their frame annotations were empty. Any foreground pixel on a sampled frame counted as a false alert. Clear and encrypted capped models flagged exactly the same frames within each seed (Table 2). At seed 41, the four procedures contributed 28, 29, 29 and 29 flagged frames out of 30. Training seeds reuse these four patients.

At seed 41 we also evaluated ten box-positive frames from each of the 11 remaining patients, stratified by temporal rank among annotated frames. The 110 frames contained 113 boxes representing 43 of the 46 recorded lesions. A foreground mask touched a box on 91, 93 and 93 frames under sample weighting, clear capped weighting and BGV capped weighting, respectively. They touched 93, 94 and 94 of the 113 box instances. Only one pixel changed class between capped models, outside the boxes.

The highest-logit pixel for each model fell inside a box on 15, 20 and 20 frames. A fixed center pixel hit a box on 19. The clear capped peak hit ten frames missed by the center and missed nine hit by the center. Its advantage of 0.91 percentage points had a post hoc 95% percentile bootstrap interval of −7.27 to 10.00 points, resampling whole procedures. Boxes covered 4.33% of the grid and 91.20% of capped foreground pixels lay outside them. The spatial control shows how frequently a central prediction can coincide with a box in this sample.

Box annotations and discontinuous sampling leave contour accuracy, detection during a complete examination and alert duration unresolved. This experiment covers one training round and one external center. Its fixed threshold measures reproducible changes in the masks. The effect of repeated rounding over many rounds requires separate study. For example, the convergence analysis of Philippenko and Dieuleveut (2024) assumes unbiased stochastic compression for least-squares learning.

**Availability.** AIMER is distributed under the GNU AGPL v3. The [audited implementation](https://github.com/Smartappli/AIMER_2027/tree/12c704563a03712754183a9a54dea7406f51ac91) and [protocols, paired measurements and reproduction commands](https://github.com/Smartappli/AIMER_2027/tree/dc21f011ee23ab97168748582bc028ca2a1e8184/docs/etat-art/experience) have separate version identifiers. The source data are available from the [Kvasir-SEG authors](https://datasets.simula.no/kvasir-seg/) and the [REAL-Colon version 2 release](https://doi.org/10.25452/figshare.plus.22202866.v2).

## References

Carlo Biffi, Giulio Antonelli, Sebastian Bernhofer, Cesare Hassan, Daizen Hirata, Mineo Iwatate, Andreas Maieron, Pietro Salvagnini, and Andrea Cherubini. REAL-Colon: A dataset for developing real-world AI applications in colonoscopy. *Scientific Data*, 11:539, 2024. [Publisher](https://doi.org/10.1038/s41597-024-03359-0)

Sylvie Boldo, Claude-Pierre Jeannerod, Guillaume Melquiond, and Jean-Michel Muller. Floating-point arithmetic. *Acta Numerica*, 32:203–290, 2023. [Publisher](https://doi.org/10.1017/S0962492922000101)

Zvika Brakerski, Craig Gentry, and Vinod Vaikuntanathan. (Leveled) fully homomorphic encryption without bootstrapping. In *Proceedings of ITCS*, pages 309–325, 2012. [Publisher](https://doi.org/10.1145/2090236.2090262)

David Froelicher, Juan R. Troncoso-Pastoriza, Jean Louis Raisaro, Michel A. Cuendet, Joao Sa Sousa, Hyunghoon Cho, Bonnie Berger, Jacques Fellay, and Jean-Pierre Hubaux. Truly privacy-preserving federated analytics for precision medicine with multiparty homomorphic encryption. *Nature Communications*, 12:5910, 2021. [Publisher](https://doi.org/10.1038/s41467-021-25972-y)

Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun. Deep residual learning for image recognition. In *Proceedings of CVPR*, pages 770–778, 2016. [Proceedings](https://doi.org/10.1109/CVPR.2016.90)

Debesh Jha, Pia H. Smedsrud, Michael A. Riegler, Pål Halvorsen, Thomas de Lange, Dag Johansen, and Håvard D. Johansen. Kvasir-SEG: A segmented polyp dataset. In *MultiMedia Modeling*, LNCS 11962, pages 451–462, 2020. [Publisher](https://doi.org/10.1007/978-3-030-37734-2_37)

Yang Liu, Tao Fan, Tianjian Chen, Qian Xu, and Qiang Yang. FATE: An industrial grade platform for collaborative learning with data protection. *Journal of Machine Learning Research*, 22(226):1–6, 2021. [Journal](https://jmlr.org/papers/v22/20-815.html)

Brendan McMahan, Eider Moore, Daniel Ramage, Seth Hampson, and Blaise Agüera y Arcas. Communication-efficient learning of deep networks from decentralized data. In *Proceedings of AISTATS*, PMLR 54:1273–1282, 2017. [Proceedings](https://proceedings.mlr.press/v54/mcmahan17a.html)

Christian Mouchet, Juan Troncoso-Pastoriza, Jean-Philippe Bossuat, and Jean-Pierre Hubaux. Multiparty homomorphic encryption from ring-learning-with-errors. *Proceedings on Privacy Enhancing Technologies*, 2021(4):291–311, 2021. [Publisher](https://doi.org/10.2478/popets-2021-0071)

Constantin Philippenko and Aymeric Dieuleveut. Compressed and distributed least-squares regression: convergence rates with applications to federated learning. *Journal of Machine Learning Research*, 25(288):1–80, 2024. [Journal](https://jmlr.org/papers/v25/23-1040.html)

Olaf Ronneberger, Philipp Fischer, and Thomas Brox. U-Net: Convolutional networks for biomedical image segmentation. In *Proceedings of MICCAI*, LNCS 9351, pages 234–241, 2015. [Publisher](https://doi.org/10.1007/978-3-319-24574-4_28)

Sinem Sav, Apostolos Pyrgelis, Juan Ramón Troncoso-Pastoriza, David Froelicher, Jean-Philippe Bossuat, Joao Sa Sousa, and Jean-Pierre Hubaux. POSEIDON: Privacy-preserving federated neural network learning. In *Proceedings of NDSS*, 2021. [Proceedings](https://www.ndss-symposium.org/ndss-paper/poseidon-privacy-preserving-federated-neural-network-learning/)

Dun Zeng, Siqi Liang, Xiangjing Hu, Hui Wang, and Zenglin Xu. FedLab: A flexible federated learning framework. *Journal of Machine Learning Research*, 24(100):1–7, 2023. [Journal](https://jmlr.org/papers/v24/22-0440.html)

**Draft preparation.** A language model assisted with the literature search and drafting. Authorship, affiliations, funding and competing interests await confirmation by the prospective authors.
