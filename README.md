# AIMER 2027 · Atelier de modélisation en imagerie médicale

[![Contrôles Django](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml) [![Imagerie et benchmark](https://github.com/Smartappli/AIMER_2027/actions/workflows/imaging.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/imaging.yml)

Les médecins et les chercheurs disposent d’un espace par établissement pour entraîner un modèle de segmentation, compter des objets annotables et consulter les publications qui décrivent les architectures candidates. Plusieurs hôpitaux peuvent participer à une même étude fédérée en gardant leurs images sur site. L’interface est disponible en français, anglais, néerlandais et allemand.

[Guide de l’atelier](docs/atelier.md) · [Installation et exploitation](docs/exploitation.md) · [Benchmark et qualité](docs/benchmark.md) · [English](README.en.md)

Le propriétaire de chaque hôpital peut créer des espaces pour ses services ou équipes. Chaque équipe possède son sous-domaine, un responsable, ses membres et ses traitements. [Créer une équipe](docs/atelier.md#créer-un-service-ou-une-équipe)

| Pour… | Dans l’atelier |
| --- | --- |
| Délimiter une structure | Fournir des paires image–masque. Albumentations les transforme ensemble, un encodeur timm et un décodeur SMP apprennent la segmentation binaire. |
| Compter des objets distincts | Utiliser un détecteur ou un modèle de segmentation d’instances Ultralytics adapté au tissu. Le rapport contient les comptes par classe et les coordonnées de chaque détection. |
| Choisir des candidats | Rechercher une architecture dans le catalogue et consulter ses références scientifiques, leur provenance et leur lien avec la variante. |
| Entraîner à plusieurs | Démarrer une étude Flower entre des établissements ayant chacun des données locales. Le transport chiffré par fichiers utilise syft-flwr et SyftBox. |
| Suivre un traitement | Le propriétaire voit la progression, les tentatives et le résultat sur le sous-domaine de son établissement. |

## Démarrer en local

1. Installez Docker avec Compose. Copiez `.env.example` dans `.env` et renseignez six valeurs privées distinctes. Les prérequis, chemins et commandes PowerShell figurent dans le guide d’exploitation.
2. Démarrez les services, puis initialisez le stockage et le compte administrateur. La deuxième commande demande le mot de passe.

```sh
docker compose up -d --build
docker compose exec portal python manage.py initialize_workshop --email admin@example.org
```

3. Connectez-vous à l’[administration locale](http://localhost:8000/admin/). Dans **Website → Établissements de santé**, créez un établissement et attribuez son propriétaire. Les identifiants de démonstration `alpha` et `beta` correspondent aux deux workers de Compose. Le premier propriétaire retrouve ses traitements sous [alpha.localhost](http://alpha.localhost:8000/atelier/).

## Documentation

- [Installation, services, exploitation et dépannage](docs/exploitation.md)
- [Hôpitaux, membres, images, entraînement, comptage et catalogue](docs/atelier.md)
- [Fédération Flower et transport SyftBox](docs/federation.md)
- [Benchmark longitudinal, métriques, seuils et reproduction](docs/benchmark.md)
- [Qualité logicielle et contribution](CONTRIBUTING.md)
- [Visite illustrée de la gestion des membres](https://smartappli.github.io/AIMER_2027/)

Le dépôt fournit un détecteur miniature entraîné sur des formes géométriques pour vérifier les régressions. Chaque équipe choisit les poids et documente les performances de son protocole sur ses propres images de recherche.

## Licence

Le code d’AIMER2027 est distribué sous AGPL-3.0-only. Les poids importés et les données de chaque établissement ont leur propre provenance et leurs conditions d’utilisation. [Licence du dépôt](LICENSE) · [Licence d’Ultralytics](https://www.ultralytics.com/license)
