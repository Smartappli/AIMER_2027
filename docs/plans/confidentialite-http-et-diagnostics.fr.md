# Confidentialité des réponses HTTP et des diagnostics

L’examen du portail et du modèle de déploiement au commit `3331281` porte sur quatre endroits où circulent les données d’une requête. Les paramètres effectifs du proxy hospitalier, de la messagerie et des collecteurs de traces dépendent de l’installation.

| Priorité | Situation observée | Critère de vérification |
| --- | --- | --- |
| 1. Journal d’accès du proxy | Le modèle Nginx ne choisit pas de format de journal. Le format prédéfini `combined` contient la ligne de requête et le référent. | Sur deux requêtes ordinaires vers le portail et la passerelle, retrouver l’état et la durée dans le journal d’accès en utilisant une liste explicite de champs. Les chemins, paramètres et en-têtes libres sont exclus de ce format. |
| 2. Cache des réponses privées | Plusieurs vues utilisent `never_cache`, mais cette protection dépend de la vue et du chemin de réponse. Le tableau de bord institutionnel contient notamment des informations sur les membres. | Vérifier `Cache-Control` sur des pages privées, des refus et des réponses en flux. Distinguer ces cas d’une réponse centrale publique. |
| 3. Politique de contenu du navigateur | Certains PDF disposent d’une CSP `sandbox`. Le portail n’a pas de politique commune pour ses pages HTML. | Limiter les sources et opérations compatibles avec les usages vérifiés. Tester les formulaires, l’administration, l’éditeur d’annotations et l’avatar. Vérifier également l’en-tête propre aux PDF. |
| 4. Rapports d’exception | Le projet protège déjà certains champs POST. Un rapport Django peut également contenir des informations sur l’utilisateur, l’URL, les fichiers et le contexte d’exécution. | Avec `DEBUG=False`, conserver des informations de localisation de la panne et vérifier le rapport texte, HTML et le courriel complet avec des données fictives. |

## Justification

- **Journal d’accès.** OWASP recommande d’exclure des journaux les jetons d’accès et les données personnelles sensibles. Nginx permet de choisir les variables consignées avec `log_format` et d’appliquer ce format avec `access_log`. AIMER peut ainsi conserver des mesures d’exploitation sans recopier l’URL complète. [OWASP, données à exclure des journaux](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude) · [Nginx, module de journalisation HTTP](https://nginx.org/en/docs/http/ngx_http_log_module.html)
- **Cache.** La directive de réponse `no-store` demande aux caches privés et partagés de s’abstenir de conserver la requête et la réponse. Le contrôle porte sur l’en-tête émis. [IETF, RFC 9111, section 5.2.2.5](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5) · [Django 6.1, add_never_cache_headers](https://docs.djangoproject.com/en/6.1/ref/utils/#django.utils.cache.add_never_cache_headers)
- **Navigateur.** CSP définit des directives indépendantes pour les scripts, les formulaires, les objets intégrés et les cadres. Django prévoit un middleware pour les définir en un seul endroit et respecter une politique spécifique déjà émise par une vue. Les directives retenues doivent correspondre aux ressources réellement utilisées par l’application. [W3C, Content Security Policy Level 3](https://www.w3.org/TR/CSP3/) · [Django 6.1, configuration de CSP](https://docs.djangoproject.com/en/6.1/howto/csp/)
- **Diagnostics.** Django documente la personnalisation des rapports d’exception et les précautions à prendre avant de les transmettre. Une liste explicite de champs de diagnostic limite aussi la collecte lorsqu’un formulaire évolue. [Django 6.1, rapports d’erreur personnalisés](https://docs.djangoproject.com/en/6.1/howto/error-reporting/#custom-error-reports) · [OWASP, Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

## Vérifications du 12 décembre 2026

| Contrôle | Résultat observé avec des données synthétiques |
| --- | --- |
| Proxy | Nginx 1.30.9 a accepté le modèle avec `nginx -t`. Deux requêtes HTTPS vers des services locaux ont produit les statuts attendus, 204 pour le portail et 200 pour la passerelle. Chaque ligne du journal du proxy contenait les sept champs documentés, dont un identifiant distinct. |
| Cache | Les tests Django sur PostgreSQL 19 ont vérifié le tableau de bord institutionnel, les redirections, les refus et les pages introuvables. Le téléchargement signé en flux porte également `no-store`. |
| Navigateur | Chrome a chargé l’administration et exécuté les parcours d’annotation, de présentation et de reprise de génération avec la politique du portail. Les tests des deux vues PDF ont retrouvé leur politique `sandbox`. |
| Diagnostic | En configuration de production, une erreur synthétique sur une route nommée a renvoyé un statut 500 et produit un seul courriel en mémoire. Le courriel identifiait la route et l’emplacement de l’exception. Les paramètres du chemin et les messages des exceptions en étaient absents. Seule la trace de l’exception finale est conservée en cas d’exceptions chaînées. |

L’établissement doit appliquer le modèle Nginx pour que le nouveau format prenne effet. Les journaux d’erreur, les collecteurs et les archives existantes relèvent de sa configuration. [Installation hospitalière](../fr/hospital-installation.md) · [Contrôles du portail](../fr/security-review.md)
