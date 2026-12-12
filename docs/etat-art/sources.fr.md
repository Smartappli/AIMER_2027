# Registre des publications citées

Vérification du 12 décembre 2026. Pour chaque DOI, la notice Crossref a été rapprochée du titre, du premier auteur et du support cités. Pour les communications et les articles de machine learning diffusés par les actes, JMLR ou OpenReview, le lien conduit à la version publiée. Les 29 travaux ci-dessous sont regroupés par chapitre pour retrouver l’usage de chaque référence. Les quatre textes du NIST figurent à part.

## Architecture et apprentissage fédéré

Le [chapitre sur l’architecture et la fédération](architecture-federation.fr.md) emploie les publications sur l’IRM pour discuter le déploiement. Les comparaisons sur les polypes renvoient à des publications en coloscopie.

| Premier auteur | Titre | Publication |
| --- | --- | --- |
| Gaye | DataSHIELD: taking the analysis to the data, not the data to the analysis | [International Journal of Epidemiology, 2014](https://doi.org/10.1093/ije/dyu188) |
| Jodogne | The Orthanc Ecosystem for Medical Imaging | [Journal of Digital Imaging, 2018](https://doi.org/10.1007/s10278-018-0082-y) |
| Hindawi | Federated learning for lesion segmentation in multiple sclerosis: a real-world multi-center feasibility study | [Frontiers in Neurology, 2025](https://doi.org/10.3389/fneur.2025.1620469) |
| McMahan | Communication-Efficient Learning of Deep Networks from Decentralized Data | [AISTATS, PMLR, 2017](https://proceedings.mlr.press/v54/mcmahan17a.html) |
| Ogier du Terrail | FLamby: Datasets and Benchmarks for Cross-Silo Federated Learning in Realistic Healthcare Settings | [NeurIPS, 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/232eee8ef411a0a316efa298d7be3c2b-Abstract-Datasets_and_Benchmarks.html) |
| Ali | A multi-centre polyp detection and segmentation dataset for generalisability assessment | [Scientific Data, 2023](https://doi.org/10.1038/s41597-023-01981-y) |
| Chen | Towards Clinically Applicable Large-Model-Based Privacy-Preserving Polyp Segmentation: A Federated LoRA Approach to Colonoscopy | [IEEE Journal of Biomedical and Health Informatics, en ligne en 2025](https://doi.org/10.1109/JBHI.2025.3639279) |
| Lin | Federated generative prompt learning with vision foundation models: universal efficient multi-center medical image analysis | [npj Digital Medicine, 2026](https://doi.org/10.1038/s41746-026-02866-1) |

## Chiffrement homomorphe et cryptographie post-quantique

Le [chapitre sur la cryptographie](cryptographie.fr.md) s’appuie sur les constructions théoriques pour préciser les hypothèses, et sur les études biomédicales pour définir la comparaison expérimentale. La construction multipartite publiée par Mouchet en 2021 utilise BFV. Le circuit de l’atelier emploie BGV.

| Premier auteur | Titre | Publication |
| --- | --- | --- |
| Brakerski | (Leveled) fully homomorphic encryption without bootstrapping | [ITCS, 2012](https://doi.org/10.1145/2090236.2090262) |
| Mouchet | Multiparty Homomorphic Encryption from Ring-Learning-with-Errors | [Proceedings on Privacy Enhancing Technologies, 2021](https://doi.org/10.2478/popets-2021-0071) |
| Bonawitz | Practical Secure Aggregation for Privacy-Preserving Machine Learning | [ACM CCS, 2017](https://doi.org/10.1145/3133956.3133982) |
| Froelicher | Truly privacy-preserving federated analytics for precision medicine with multiparty homomorphic encryption | [Nature Communications, 2021](https://doi.org/10.1038/s41467-021-25972-y) |
| Zhou | Secure bioinformatics: privacy-preserving federated analytics using homomorphic encryption | [Bioinformatics, 2026](https://doi.org/10.1093/bioinformatics/btag081) |
| Mouchet | An Efficient Threshold Access-Structure for RLWE-Based Multiparty Homomorphic Encryption | [Journal of Cryptology, 2023](https://doi.org/10.1007/s00145-023-09452-8) |
| Bos | CRYSTALS - Kyber: A CCA-Secure Module-Lattice-Based KEM | [IEEE EuroS&P, 2018](https://doi.org/10.1109/EuroSP.2018.00032) |
| Ducas | CRYSTALS-Dilithium: A Lattice-Based Digital Signature Scheme | [IACR TCHES, 2018](https://doi.org/10.46586/tches.v2018.i1.238-268) |
| Paquin | Benchmarking Post-quantum Cryptography in TLS | [PQCrypto, 2020](https://doi.org/10.1007/978-3-030-44223-1_5) |

Les spécifications de ML-KEM et de ML-DSA paraissent en 2024. Elles fixent la référence d’implémentation. Les recommandations d’utilisation d’un KEM et de préparation aux changements d’algorithmes complètent cette lecture. [FIPS 203, 2024](https://doi.org/10.6028/NIST.FIPS.203) · [FIPS 204, 2024](https://doi.org/10.6028/NIST.FIPS.204) · [SP 800-227, 2025](https://doi.org/10.6028/NIST.SP.800-227) · [CSWP 39, mise à jour de 2026](https://doi.org/10.6028/NIST.CSWP.39-upd1)

## Validation en imagerie

Le [chapitre sur la validation](validation-imagerie.fr.md) distingue l’accord entre lecteurs, la mesure des segmentations, l’évaluation des cartes de saillance et la décision de diffuser un modèle. Jha et ses collègues ont publié dans le volume 99 de *Medical Image Analysis*, daté de janvier 2025. Le millésime 2024 apparaît dans le DOI.

| Premier auteur | Titre | Publication |
| --- | --- | --- |
| Warfield | Simultaneous Truth and Performance Level Estimation (STAPLE): An Algorithm for the Validation of Image Segmentation | [IEEE Transactions on Medical Imaging, 2004](https://doi.org/10.1109/TMI.2004.828354) |
| Jha | Validating polyp and instrument segmentation methods in colonoscopy through Medico 2020 and MedAI 2021 Challenges | [Medical Image Analysis, 2025](https://doi.org/10.1016/j.media.2024.103307) |
| Maier-Hein | Metrics reloaded: recommendations for image analysis validation | [Nature Methods, 2024](https://doi.org/10.1038/s41592-023-02151-z) |
| Adebayo | Sanity Checks for Saliency Maps | [NeurIPS, 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html) |
| Saporta | Benchmarking saliency methods for chest X-ray interpretation | [Nature Machine Intelligence, 2022](https://doi.org/10.1038/s42256-022-00536-x) |
| Pillutla | Robust Aggregation for Federated Learning | [IEEE Transactions on Signal Processing, 2022](https://doi.org/10.1109/TSP.2022.3153135) |

## Revues visées et responsabilité éditoriale

La [note sur les revues](revues.fr.md) cite trois logiciels publiés par JMLR et deux études expérimentales parues dans TMLR. L’article de Liang et ses collègues examine les erreurs de détecteurs de texte. Les règles éditoriales et les frais sont documentés auprès des revues dans la note.

| Premier auteur | Titre | Publication |
| --- | --- | --- |
| Zeng | FedLab: A Flexible Federated Learning Framework | [JMLR, 2023](https://jmlr.org/papers/v24/22-0440.html) |
| Liu | FATE: An Industrial Grade Platform for Collaborative Learning With Data Protection | [JMLR, 2021](https://jmlr.org/papers/v22/20-815.html) |
| Zhang | PFLlib: A Beginner-Friendly and Comprehensive Personalized Federated Learning Library and Benchmark | [JMLR, 2025](https://jmlr.org/papers/v26/23-1634.html) |
| Shuai | Distributionally Robust Alignment for Medical Federated Vision-Language Pre-training Under Data Heterogeneity | [TMLR, juin 2025](https://openreview.net/pdf?id=hb3ZGvBja4) |
| Beitollahi | Foundation Models Meet Federated Learning: A One-shot Feature-sharing Method with Privacy and Performance Guarantees | [TMLR, avril 2025](https://openreview.net/pdf?id=55593xywWG) |
| Liang | GPT detectors are biased against non-native English writers | [Patterns, 2023](https://doi.org/10.1016/j.patter.2023.100779) |

## Comparateur supplémentaire du manuscrit

Sav et ses collègues décrivent un système de calcul multipartite pour l’apprentissage de réseaux de neurones, sous un modèle d’adversaire passif. Ce trentième travail situe la portée du calcul protégé revendiqué dans l’article de l’atelier. Sinem Sav et al., *POSEIDON: Privacy-Preserving Federated Neural Network Learning*, NDSS, 2021. [Publication](https://doi.org/10.14722/ndss.2021.24119)
