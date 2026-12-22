# Pilotage de la performance d'un portefeuille d'assurance auto (Power BI)

Tableau de bord de performance commerciale et de rentabilité pour un assureur auto en vente directe.

> **Données simulées.** Projet personnel de démonstration. Les chiffres ne viennent d'aucun assureur et les écarts entre segments découlent en grande partie des hypothèses du simulateur.

![Page Synthèse](captures/1_synthese.jpg)

## Questions traitées

| Page | Question |
|---|---|
| Synthèse | Le portefeuille est-il rentable, et qu'est-ce qui a changé en un an ? |
| Commercial | Quels canaux transforment les devis, et à quel coût ? |
| Rentabilité | Quels segments gagnent ou perdent de l'argent ? |
| Sinistralité | La charge vient-elle de la fréquence ou du coût moyen ? |
| Fidélisation | À partir de quelle hausse de prix les clients partent-ils ? |

## Résultats sur 2026 (janvier à novembre, données simulées)

- La prime acquise augmente de 15,8 %, mais le ratio combiné passe de 97,1 % à 97,7 %.
- Trois segments sont en perte : comparateur (110,5 %), 18-24 ans en tous risques (138,8 %), véhicules électriques (128,7 %).
- Au-delà de 8 % de hausse, 20,3 % des clients partent à l'échéance, contre 8,4 % sous 5 %.

L'analyse détaillée et les recommandations sont dans [Analyse_Pilotage_Auto.docx](Analyse_Pilotage_Auto.docx).

## Modèle et outils

- Power BI (projet `.pbip` : modèle en TMDL, rapport en PBIR), 110 mesures DAX dont les comparaisons N-1
- Schéma en étoile : 6 tables de faits et 7 dimensions
- Python (pandas, numpy) pour simuler environ 30 000 contrats de 2024 à 2026

| Dossier | Contenu |
|---|---|
| `PilotageAuto.pbix` | Rapport avec les données, à ouvrir directement |
| `PilotageAuto.SemanticModel/` | Tables, relations et mesures DAX |
| `PilotageAuto.Report/` | Pages et visuels |
| `scripts/` | Simulation des données et génération du modèle et du rapport |
| `donnees/` | Fichiers CSV simulés |

## Définitions

- **S/P** : charge des sinistres / prime acquise
- **Ratio combiné** : S/P + ratio de frais (rentable sous 100 %)
- **Fréquence** : sinistres / années-contrat
- **Taux de résiliation** : résiliations / années-contrat

## Reproduire

Ouvrir `PilotageAuto.pbix`. Pour actualiser les données, indiquer le chemin du dossier `donnees` dans le paramètre Power BI `DossierDonnees`.

## Autres pages

![Commercial](captures/2_commercial.jpg)
![Rentabilité](captures/3_rentabilite.jpg)
![Sinistralité](captures/4_sinistralite.jpg)
![Fidélisation](captures/5_fidelisation.jpg)
