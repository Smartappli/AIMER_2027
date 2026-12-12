# AIMER: Auditing the Reference Mean in Encrypted Federated Model Averaging

## Abstract

When one hospital contributes most of the examples, the choice of site weights can matter more than the precision of encrypted averaging. AIMER lets a reviewer test both effects against a specified reference. We crossed three vector lengths with three site-size profiles and repeated each combination with fresh keys. All 442,368 opened coordinates matched the integer reference. On these synthetic inputs, changing the weighting policy alone shifted one coordinate by 1.844. With weights fixed, the largest error before conversion to the model’s parameter type was 2⁻²¹. In nine further rounds we reloaded the stored float32 checkpoints. All 147,456 values matched the correctly rounded means of the opened integers, yet 966 exceeded the half-step error against the unquantized inputs. The tools identify which reference applies to the ciphertext, the opened sum, and the model a hospital actually receives.

**Keywords** Federated learning, secure aggregation, research software, numerical reproducibility, medical imaging

## 1. Which average should a hospital expect?

Consider a consortium in which one hospital contributes nearly all the examples. If the consortium gives that hospital at most half the total weight, a researcher checking the encrypted result against a conventional sample-weighted average may diagnose a numerical failure even when the cryptographic computation is exact. The choice of reference matters as soon as the sites disagree on a coordinate. It can go unnoticed in a balanced test.

Researchers already have software for choosing and deploying federated algorithms. FedLab exposes communication and optimization as configurable components (Zeng et al., 2023). FATE implements several forms of secure collaborative computation (Liu et al., 2021). FAMHE demonstrated multiparty encrypted analysis on survival and genome-wide association tasks (Froelicher et al., 2021). POSEIDON protects training and evaluation of a distributed neural network (Sav et al., 2021). In AIMER, local training takes place in clear at each hospital. The protected operation starts when locally trained models are combined. This gives rise to a specific question for the person releasing the result. Can a reviewer recover which mean an implementation was asked to compute, check the integer that was actually opened, and measure the extra storage needed when one more coordinate requires a second ciphertext? We give a runnable check for each quantity.

## 2. From a local update to a released model

AIMER separates the hospital trainer, its evaluator and a coordinator. All three authorized evaluators can read the three candidate checkpoints in a private exchange and check the proposed aggregate. The coordinator receives encrypted contributions and combines them without access to that exchange. Opening the sum requires a share from each of the three evaluators. The release service checks the signed record and candidate digest before publication. This division matters for interpretation. An evaluator has access to material that the coordinator does not receive in cleartext. All three institutions must participate for this opening procedure to finish. Multiparty lattice protocols and their assumptions are described by Mouchet et al. (2021). The software test below addresses arithmetic correctness within this workflow.

## 3. Reference values for a released parameter

Let nᵢ be the positive number of examples reported by site i, and let xᵢ denote one coordinate before quantization. Sample weighting in federated averaging gives a coefficient proportional to nᵢ (McMahan et al., 2017). AIMER instead assigns the integer weight wᵢ = min(nᵢ, Σⱼ≠ᵢ nⱼ). Write μₙ and μw for the real-valued means under the respective weights. Both are defined on exactly the same three coordinates.

With scale S = 2²⁰, site i encodes qᵢ = round-even(Sxᵢ). The BGV helper evaluates a sum of products by public integer weights, a shallow use of leveled homomorphic encryption (Brakerski et al., 2012). The primary test checks that the opened numerator equals Σᵢ wᵢqᵢ coordinate by coordinate. Before casting back to the model's parameter type, its normalized value differs from μw by at most 1/(2S), because the normalized weights are nonnegative and sum to one. The bound assumes representable inputs and an integer sum inside the centered plaintext interval. In the audited profile the largest permitted absolute numerator is 100,663,296,000,000, below the centered limit of 562,949,952,339,968. Comparing μw with μₙ before quantization measures the effect of site weighting in model-coordinate units. A third reference is needed for the stored parameter: the nearest representable binary32 value to the exact normalized sum, with ties rounded to even (Boldo et al., 2023).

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

A suitable next comparison would freeze the local checkpoints and evaluate three candidates on the same held-out cases: an unencrypted sample-weighted mean, an unencrypted capped mean and its encrypted counterpart. Evaluating their predictions would isolate the effect of weighting from the effect of the numerical path on the same images. Training over many rounds poses another question. Philippenko and Dieuleveut (2024), for example, analyze how unbiased stochastic compression affects convergence in least-squares learning. Our checks cover a deterministic encoding and a single aggregation at a time. They leave open how often a stored difference changes a contour or persists through later training.

**Availability.** AIMER is distributed under the GNU AGPL v3. The [audited implementation](https://github.com/Smartappli/AIMER_2027/tree/12c704563a03712754183a9a54dea7406f51ac91) and the [experiment, raw measurements and reproduction commands](https://github.com/Smartappli/AIMER_2027/tree/1f46c207ab86dfbad3ce3389b381178bd612c569/docs/etat-art/experience) are versioned separately. Cryptographic randomness is generated anew. The script compares deterministic numerical results and sizes on each run.

## References

Sylvie Boldo, Claude-Pierre Jeannerod, Guillaume Melquiond, and Jean-Michel Muller. Floating-point arithmetic. *Acta Numerica*, 32:203–290, 2023. [Publisher](https://doi.org/10.1017/S0962492922000101)

Zvika Brakerski, Craig Gentry, and Vinod Vaikuntanathan. (Leveled) fully homomorphic encryption without bootstrapping. In *Proceedings of ITCS*, pages 309–325, 2012. [Publisher](https://doi.org/10.1145/2090236.2090262)

David Froelicher, Juan R. Troncoso-Pastoriza, Jean Louis Raisaro, Michel A. Cuendet, Joao Sa Sousa, Hyunghoon Cho, Bonnie Berger, Jacques Fellay, and Jean-Pierre Hubaux. Truly privacy-preserving federated analytics for precision medicine with multiparty homomorphic encryption. *Nature Communications*, 12:5910, 2021. [Publisher](https://doi.org/10.1038/s41467-021-25972-y)

Yang Liu, Tao Fan, Tianjian Chen, Qian Xu, and Qiang Yang. FATE: An industrial grade platform for collaborative learning with data protection. *Journal of Machine Learning Research*, 22(226):1–6, 2021. [Journal](https://jmlr.org/papers/v22/20-815.html)

Brendan McMahan, Eider Moore, Daniel Ramage, Seth Hampson, and Blaise Agüera y Arcas. Communication-efficient learning of deep networks from decentralized data. In *Proceedings of AISTATS*, PMLR 54:1273–1282, 2017. [Proceedings](https://proceedings.mlr.press/v54/mcmahan17a.html)

Christian Mouchet, Juan Troncoso-Pastoriza, Jean-Philippe Bossuat, and Jean-Pierre Hubaux. Multiparty homomorphic encryption from ring-learning-with-errors. *Proceedings on Privacy Enhancing Technologies*, 2021(4):291–311, 2021. [Publisher](https://doi.org/10.2478/popets-2021-0071)

Constantin Philippenko and Aymeric Dieuleveut. Compressed and distributed least-squares regression: convergence rates with applications to federated learning. *Journal of Machine Learning Research*, 25(288):1–80, 2024. [Journal](https://jmlr.org/papers/v25/23-1040.html)

Sinem Sav, Apostolos Pyrgelis, Juan Ramón Troncoso-Pastoriza, David Froelicher, Jean-Philippe Bossuat, Joao Sa Sousa, and Jean-Pierre Hubaux. POSEIDON: Privacy-preserving federated neural network learning. In *Proceedings of NDSS*, 2021. [Proceedings](https://www.ndss-symposium.org/ndss-paper/poseidon-privacy-preserving-federated-neural-network-learning/)

Dun Zeng, Siqi Liang, Xiangjing Hu, Hui Wang, and Zenglin Xu. FedLab: A flexible federated learning framework. *Journal of Machine Learning Research*, 24(100):1–7, 2023. [Journal](https://jmlr.org/papers/v24/22-0440.html)

**Draft preparation.** A language model assisted with the literature search and drafting. Authorship, affiliations, funding and competing interests await confirmation by the prospective authors.
