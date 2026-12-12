# Garde-fous pour la recherche et la synthèse documentaires

## Périmètre et constats

L'audit porte sur trois décisions prises entre la recherche et l'affichage d'une réponse. Les constats ci-dessous correspondent au commit `1e3aca3`.

| Parcours | Comportement observé | Conséquence |
| --- | --- | --- |
| Synthèse des PDF publics | `proof_options` propose un choix de fragments. Au retour, `generate` appelle `resolve` avec toute la liste des passages retrouvés. | Une réponse du moteur qui s'écarte des choix proposés peut franchir la vérification de provenance. |
| Synthèse d'une base privée | `workspace_synthesis.generate` vérifie le modèle local, les identifiants de citation, le fragment copié et les nombres. Le parcours public relit aussi chaque affirmation avec son passage. | Une réserve telle que « pourrait » peut disparaître alors que la citation et les nombres restent exacts. |
| Recommandation depuis une base privée | Le portail envoie l'objectif scientifique au service. Pour certains objectifs, le service peut choisir un thème bibliographique générique en l'absence de mots-clés publics. | La consultation peut déclencher une requête à un fournisseur externe, même si le texte privé reste dans l'établissement. |

## Plan et critères de recette

1. **Limiter la synthèse publique aux preuves proposées.** Contrôler au retour le nombre d'affirmations et l'association exacte entre l'identifiant et le fragment proposés lors de cet appel. Conserver la vérification d'unicité sur tous les passages retrouvés. Tester une réponse valide, une citation hors sélection et un fragment différent du même passage.
2. **Relire les affirmations privées sur le serveur autorisé.** Appliquer les règles communes de langue et de fidélité au passage, dans le budget de temps du parcours privé. Le relecteur reçoit une affirmation et son passage. Vérifier la conservation d'une affirmation étayée, le rejet d'une affirmation insuffisamment étayée et le retour aux extraits en cas d'indisponibilité.
3. **Réserver la recherche en base privée aux sources locales.** Faire porter ce choix sur l'appel au service, y compris si un thème générique est disponible. Tester l'absence d'appel bibliographique externe et la présence de résultats locaux. Vérifier aussi qu'une recherche publique explicite conserve l'accès aux fournisseurs configurés.

## Comportement vérifié

**PDF publics.** Le service rapproche chaque affirmation de la liste de preuves envoyée lors de la génération. Une seule preuve proposée autorise une affirmation. Avec plusieurs passages proposés, le maximum est de deux affirmations. Chaque identifiant conserve son rang dans la recherche d'origine, y compris lorsqu'un passage intermédiaire a été écarté. Si le brouillon utilise un autre fragment du même passage, cite deux fois la même source ou dépasse le nombre autorisé, le portail présente les extraits originaux. Les tests de [synthèse PDF](../../imaging/tests/test_pdf_synthesis.py) couvrent aussi la reprise de la génération avec deux affirmations valides.

**Bases privées.** Le portail demande la relecture au modèle installé qui a rédigé le brouillon, en réutilisant la même connexion logique au serveur autorisé. Chaque appel transmet uniquement une affirmation et son passage dans les données à juger. La rédaction et la relecture partagent le délai de 20 secondes. Une réponse complète conserve les affirmations acceptées individuellement. Une panne pendant la relecture rétablit tous les extraits sélectionnés, même si le contrôle avait déjà accepté une première affirmation. Les [tests du parcours privé](../../website/test_workspace_knowledge.py) couvrent notamment une traduction française étayée, une conclusion insuffisamment étayée, un verdict dans une autre langue, les versions de PDF et l'isolement entre établissements.

**Recherche depuis une base privée.** Le portail impose `literature_scope=local` au service `/recommend`. Le catalogue reste consultable et le champ `literature` est vide. Le ticket signé de reprise conserve cette portée. Les tickets de l'ancienne version, qui ne précisent pas la portée, reprennent en mode local pendant le reste de leurs cinq minutes de validité. Pour un déploiement progressif, mettre à jour le service de recommandation avant le portail afin qu'il reconnaisse le nouveau champ. Les [tests du service](../../imaging/tests/test_knowledge_search.py) exercent la recherche de U-Net avec et sans mots-clés publics et vérifient que le chemin public peut toujours consulter les deux fournisseurs. Les [tests du portail](../../website/test_imaging.py) couvrent les reprises.

## Fondements et limites

Gao et ses collègues évaluent séparément le soutien que les citations apportent aux affirmations et la pertinence de chaque citation. Dans AIMER, l'appartenance du fragment à la sélection peut être vérifiée par le code. L'interprétation de la phrase entière demande une vérification complémentaire. [Gao et al., EMNLP 2023, § 3.3](https://aclanthology.org/2023.emnlp-main.398.pdf#page=4)

Les expériences de Joren et ses collègues montrent qu'un contexte pertinent peut contenir trop peu d'information pour répondre. Cela motive le retour aux extraits et la présence de témoins positifs dans les tests pour détecter aussi les rejets excessifs. [Joren et al., ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/33dffa2e3d2ab74a783d1a8c292f66d9-Abstract-Conference.html)

Le NIST recommande de vérifier sources et citations avant déploiement et pendant l'exploitation. Les tests de régression proposés contrôlent les décisions du logiciel avec des réponses de modèle déterminées à l'avance. Mesurer les erreurs d'un modèle installé demanderait une évaluation indépendante de ses réponses sur des documents représentatifs. [NIST AI 600-1, MEASURE 2.5, action MS-2.5-003](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf#page=35)

Le principe de minimisation du W3C invite à limiter les transferts à ce qui sert l'objectif de l'utilisateur. Lors de la consultation d'une base privée, interroger le catalogue institutionnel suffit à conserver les recommandations locales. [W3C, Privacy Principles, § 2.2](https://www.w3.org/TR/2025/STMT-privacy-principles-20250515/#data-minimization)
