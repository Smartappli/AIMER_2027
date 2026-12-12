# AIMER: Auditing the Reference Mean in Encrypted Federated Model Averaging

## Abstract

When one hospital supplies most of the examples, a large difference between two federated averages can arise from the weights assigned to the sites. AIMER traces that difference from encrypted addition through model storage to segmentation. Across 27 synthetic rounds, all 442,368 opened coordinates matched the integer reference. In nine further rounds all 147,456 stored parameters were correctly rounded, although 966 exceeded the tolerance for the mean before storage. We then applied three averages of the same trained checkpoints to 120 held-out Kvasir-SEG images. Capping the site weights changed 64,476 pixel classifications. With the capped weights fixed, the clear and encrypted aggregation paths gave identical binary masks on all 120 images, despite differences in the underlying probabilities. At an independent Italian center, all three models marked the same 115 of 120 sampled frames from four procedures with no recorded polyps. The two capped models differed at two pixels across these frames. Agreement between aggregation methods can thus accompany frequent false alerts.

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

For training and an initial evaluation we used Kvasir-SEG, a collection of Norwegian endoscopy images with expert-reviewed polyp masks (Jha et al., 2020). The MediaEval organizers list 880 images for training and 120 for validation. We set the 120 validation images aside before fitting any model or choosing settings. Every reference mask in this set contained foreground. Of the 880 training images, 128 served to fit a shared starting model from random initialization over two epochs. Three simulated sites then trained for one epoch each on disjoint sets of 528, 160 and 64 images. We used the workshop's U-Net architecture (Ronneberger et al., 2015) with a ResNet-18 encoder (He et al., 2016). All three aggregates used the same local checkpoints and retained the shared model's normalization buffers.

We computed the sample-weighted and capped means in cleartext. For the third model we applied the workshop's BGV protocol to all 14,328,209 trainable parameters with the same capped weights (224, 160, 64). After opening the sum, we ran inference in cleartext with all three stored models on the same full frames resized to 96 × 96 pixels. A positive logit marked foreground. For each of the 1,105,920 pixels we compared both the foreground probability and the binary decision. We also computed Dice against the reference mask for each image, then averaged across the 120 images.

Mean image Dice on Kvasir-SEG was 0.3718 with sample weighting and 0.3855 with either capped model. Capping the weights increased Dice on 92 images and reduced it on 28. With weights fixed, the predicted probabilities differed at 1,081,336 pixels. The largest absolute difference was 0.00002435, and no pixel crossed the foreground threshold. The published split supplies no patient identifiers for checking independence.

For external evaluation we used recordings from Nuovo Regina Margherita in Rome, the site of trial NCT04884581, released as cohort 002 in REAL-Colon (Biffi et al., 2024). We included all four procedures with zero recorded lesions and verified that every frame annotation in those procedures contained no lesion box. For each recording, we divided the central 80% of its duration into 30 equal intervals and took the first frame encountered in archive order in each interval. We kept the original preprocessing and threshold. On a reference-negative frame, any pixel classified as foreground counted as a false alert.

**Table 2.** Changes in the binary prediction on paired frames. Each dataset contributed 120 frames on a 96 × 96 grid. The contrasts use the same local checkpoints throughout.

| Comparison | Dataset | Masks changed | Pixels changed |
| --- | --- | ---: | ---: |
| Clear sample-weighted vs. clear capped | Kvasir-SEG | 120 | 64,476 |
| Clear capped vs. BGV capped | Kvasir-SEG | 0 | 0 |
| Clear sample-weighted vs. clear capped | REAL-Colon | 115 | 65,923 |
| Clear capped vs. BGV capped | REAL-Colon | 2 | 2 |

All three models raised a false alert on the same 115 of 120 Italian frames (95.8%). The counts by procedure were 28, 29, 29 and 29 of 30. The sample-weighted model marked 379,821 of 1,105,920 pixels, the capped clear model 337,050, and the capped BGV model 337,052. The largest probability difference between the two capped models was 0.00002828. Their two pixel changes occurred on different frames that already had foreground. Agreement on whether to alert therefore concealed substantial overprediction by all three models. These 120 frames came from four patients. Sparse frame sampling leaves the frequency of distinct alert episodes and their duration unknown. This negative sample provides no estimate of sensitivity or contour accuracy at the Italian center.

Over multiple training rounds, deviations could accumulate. Philippenko and Dieuleveut (2024) analyze convergence under unbiased stochastic compression in least-squares learning. We examined one aggregation, one initialization and one threshold.

**Availability.** AIMER is distributed under the GNU AGPL v3. The [audited implementation](https://github.com/Smartappli/AIMER_2027/tree/12c704563a03712754183a9a54dea7406f51ac91) and the [experiment, raw measurements and reproduction commands](https://github.com/Smartappli/AIMER_2027/tree/e34a07ca2fc70a7ec0c29ed414bae01b8242c894/docs/etat-art/experience) are versioned separately. Cryptographic randomness is generated anew. A second execution repeated training, generated fresh key shares and reproduced the complete image report byte for byte, including the checkpoint digests and paired results. We obtained Kvasir-SEG from the [dataset authors](https://datasets.simula.no/kvasir-seg/) and REAL-Colon from the [version 2 data release](https://doi.org/10.25452/figshare.plus.22202866.v2).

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
