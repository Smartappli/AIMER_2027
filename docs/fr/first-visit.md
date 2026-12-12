# Première visite de l’atelier d’imagerie

[English](../first-visit.md) · **Français** · [Nederlands](../nl/first-visit.md) · [Deutsch](../de/first-visit.md)

Pour découvrir l’atelier, essayez de compter des cellules sur une image de microscope fictive. L’exercice se déroule dans le navigateur avec votre compte membre. Vous pouvez le suivre sans installer de logiciel ni ouvrir un dossier de patient.

## 1. Trouver votre espace

Dans l’atelier et le catalogue, appuyez sur Tab pour afficher **Aller au contenu principal**, puis sur Entrée pour passer l’en-tête. La tabulation suivante atteint une commande du contenu. Le menu de langue affiche chaque langue sous son nom propre.

Ouvrez l’adresse figurant dans votre invitation. Connectez-vous, choisissez votre langue et vérifiez le nom de l’établissement ou de l’équipe en haut de page. Un espace (ou *tenant*) regroupe ses membres, leurs droits et leurs traitements. Sans compte, la [visite en images](index.html) montre les écrans du propriétaire et du membre.

## 2. Choisir ce que vous voulez mesurer

```mermaid
flowchart TD
    Q["Quelle est votre question ?"]
    Q --> S["Quels pixels appartiennent au tissu ?"]
    S --> M["La segmentation produit un masque"]
    Q --> C["Combien de cellules distinctes voit-on ?"]
    C --> N["Le dénombrement donne des positions et un nombre"]
    Q --> L["À quel groupe appartient l’image entière ?"]
    L --> K["La classification attribue une étiquette"]
```

Un **modèle** est un programme entraîné à partir d’exemples. Une **annotation** indique ce qu’il faut reconnaître, par exemple un cadre autour d’une cellule. Un **masque** est une image de mêmes dimensions dont les pixels marqués délimitent la région d’intérêt. Dans le portail, vous pouvez segmenter une région et compter des objets. Le benchmark de recherche permet aussi d’évaluer la classification d’une image entière.

## 3. Faire un essai de comptage

1. Dans l’en-tête de votre établissement, ouvrez l’espace d’exercices et choisissez l’exercice de dénombrement. Relevez le nombre d’objets de référence.
2. Modifiez le seuil de confiance, c’est-à-dire la note minimale pour retenir une détection. Observez quels objets disparaissent quand vous augmentez ce seuil.
3. Comptez à part les objets manqués et les détections en trop. Imaginons **10** cellules de référence et **9** objets détectés, dont un débris. Le système a trouvé **8** vraies cellules, en a manqué **2** et a compté **1** objet en trop. Un total proche de dix peut masquer des erreurs.

## 4. Interroger le catalogue et vérifier ses sources

Essayez « Je veux compter des cellules qui se touchent sur des images de microscopie 2D. Mes annotations sont des rectangles. Quels modèles ont été évalués sur des images comparables ? » Ouvrez une étude citée. Vérifiez ce qu’elle comptait, qui a annoté les images et si un autre établissement a testé le modèle. Un champ vide dans la fiche de preuve signale un point à vérifier. L’avatar peut lire la réponse à voix haute.

## Pour continuer

- **Recherche ou analyse** — [préparer une image et un masque](workshop.md), [lire les preuves scientifiques](knowledge.md) ou [comparer les résultats dans le temps](benchmark.md).
- **Propriétaire d’espace** — [gérer l’équipe et la file de traitements](workshop.md), puis [préparer une étude avec un autre hôpital](federation.md).
- **Équipe informatique** — [installer le service](hospital-installation.md), [lire le schéma des services](architecture.md) et [configurer l’agrégation chiffrée](secure-aggregation.md).

[Annoter un exemple et segmenter une zone](image-annotation.md).
