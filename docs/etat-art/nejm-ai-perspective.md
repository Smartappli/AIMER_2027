# When One Endoscopy Unit Asks to Hold a Shared AI Update

Imagine that three endoscopy units have trained a polyp-segmentation model together. Two units see little change after an update. At the third, a clinician reviewing the model's outlines notices that several flat lesions are poorly delineated. The finding might reflect a change of endoscope, a difference in how readers draw the boundary, or a genuine loss of performance. The other units are ready to move on. Who can pause the update, which version stays in use, and what evidence would justify lifting the hold?

A local evaluation can change a decision even after software has reached the market. In a prospective silent evaluation of radiographs in the British National Health Service, Bartsch and colleagues found that a commercial tool missed 17 of 126 dangerously placed nasogastric tubes. They questioned its suitability as the primary aid for verifying placement.¹ Endoscopy has its own gap between a technical result and a clinical outcome. In a randomized colonoscopy study, Schöler and colleagues analyzed 240 patients and found no significant improvement in adenoma detection with computer assistance.² Neither study evaluated the release of a shared segmentation model. Both illustrate why a service needs to specify the error that would make it change course.

## What is the unit of a release decision?

A patient, a procedure, a video frame, and a model update provide four different denominators. A segmentation score describes agreement with a reference mask. It cannot establish that an endoscopist saw a lesion earlier, that a biopsy was appropriate, or that a patient benefited. Conversely, a model update can warrant investigation even when its mean score barely moves. One site may receive few examples of the lesion type that accounts for nearly all its errors. A local reviewer needs the underlying cases and their provenance before assigning a cause to the change.

Consider an illustration from AIMER, an open-source research workshop. Its synthetic benchmark can replay two release policies on exactly the same three-site updates. Both can quarantine a candidate for a sufficiently large local deterioration. For smaller changes, one policy allows two sites to corroborate a warning at a single cutoff. The other uses different cutoffs for agreement by two or by three sites. The unit in this example is one simulated update round. The generator assigns the incident labels. An incident is counted as intercepted when the aggregate or a candidate from an affected site is quarantined. On a clean round, any quarantine counts as a false alert.

Across 20 panels, each with 48 incident rounds and 48 clean rounds, the two rules disagreed in both directions (Table 1). The single-cutoff rule intercepted 43 incidents missed by the tiered rule. The tiered rule intercepted 24 missed by the single-cutoff rule. A committee that sees only the net difference of 19 misses an important opportunity: the 24 rounds in which switching to the apparent winner would remove a safeguard. On the separate fixed 96-round fixture supplied with the workshop, even the ordering changes, with 36 of 48 incidents intercepted by the single-cutoff rule and 37 by the tiered rule.

**Table 1.** Paired decisions on the same simulated updates. In the incident column, each entry counts successful interception under the indicated rule. In the clean column, it counts an unnecessary quarantine. The imposed 50% incident frequency is a property of the simulation.

| Rules producing the counted event | Incident rounds | Clean rounds |
| --- | ---: | ---: |
| Both rules | 676 | 64 |
| Single-cutoff rule only | 43 | 54 |
| Tiered rule only | 24 | 20 |
| Neither rule | 217 | 822 |
| Total | 960 | 960 |

## What does a precaution cost?

Suppose, for illustration, that one update in ten contains an incident and that the conditional rates in this simulation carry over. Per 1,000 updates, the single-cutoff rule would then intercept about two additional incidents and impose about 32 additional quarantines on clean rounds. In a simple comparison that prices only these two outcomes, it would be preferable if missing an incident cost more than about 16 unnecessary holds. Neither the frequency nor this cost ratio has been measured in endoscopy. A delayed update might leave an existing blind spot in place. A missed incident might prompt an investigation at one hospital or expose several hospitals to the same defect. The counts give a committee a concrete question to debate. They cannot choose the policy for it.

## Before a change reaches the procedure room

We propose that each participating unit retain authority to pause local activation. Its review record should identify the old and new model versions, which cases triggered concern, the relevant denominator, who can adjudicate the cases, and when the team will reconsider. A research consortium can share a candidate for evaluation while a particular unit continues to use its previously authorized workflow. New local cases should be reserved for checking the decision after the thresholds have been fixed. Feng and colleagues describe how the choice of monitoring endpoint, data source, and statistical procedure shapes what a clinical AI service can detect.³ All three choices belong in the record.

The next test should run prospectively in silent mode. At each site, candidate and incumbent would process the same consecutive procedures without showing candidate outputs to clinicians. Independent readers would review discordant cases and a prespecified sample of concordant cases, blinded to model identity. The unit would record action-worthy errors per procedure, review hours, time to disposition, missing videos and the number of cases with an uncertain reference. It would also keep procedures from the same patient together when estimating uncertainty. Such a study could tell a committee whether its holds find errors worth acting on and how much review they require. Demonstrating a benefit from displaying the updated outlines during care would require a subsequent comparison in clinical use.

In their implementation study of ambient AI, Afshar and colleagues documented how a change to a note template disrupted documentation accuracy and how the team traced and corrected the problem.⁴ An endoscopy service needs the same capacity to investigate its own workflow. Before its next update arrives, the most useful agreement the three units can reach may be who answers the clinician who asks for a pause, which cases that person will see, and when the unit will receive a decision.

## References

1. Bartsch AM, Packer J, Storey M, et al. External validation of a commercially available AI tool for nasogastric tube position decision support in the NHS: a prospective silent trial. NEJM AI 2026;3(3). [doi:10.1056/AIoa2500823](https://doi.org/10.1056/AIoa2500823)

2. Schöler J, Alavanja M, de Lange T, Yamamoto S, Hedenström P, Varkey J. Impact of AI-aided colonoscopy in clinical practice: a prospective randomised controlled trial. BMJ Open Gastroenterol 2024;11:e001247. [doi:10.1136/bmjgast-2023-001247](https://doi.org/10.1136/bmjgast-2023-001247)

3. Feng J, Xia F, Singh K, Pirracchio R. Not all clinical AI monitoring systems are created equal: review and recommendations. NEJM AI 2025;2(2). [doi:10.1056/AIra2400657](https://doi.org/10.1056/AIra2400657)

4. Afshar M, Resnik F, Baumann MR, et al. A novel playbook for pragmatic trial operations to monitor and evaluate ambient artificial intelligence in clinical practice. NEJM AI 2025;2(9). [doi:10.1056/AIdbp2401267](https://doi.org/10.1056/AIdbp2401267)

**Data and code.** The [public benchmark](https://github.com/Smartappli/AIMER_2027/tree/122df0dcea942350c85af94b49abab5c3ad9dec9/imaging/benchmarks) contains the generator, policy files and paired scoring procedure. The [accompanying supplement](https://github.com/Smartappli/AIMER_2027/blob/bd3c0f83b80c9f337987b8959f8ba2f173fd701f/docs/etat-art/experience/decisions.fr.md) gives the reproduction commands and the cost calculation. The opening scenario is hypothetical. No patient records were used in the replay.

**Acknowledgments.** OpenAI’s Codex assisted with the literature search, drafting and arithmetic checks. Prospective authors must independently review the evidence and interpretation, identify their contributions, and complete funding and competing-interest statements before submission.
