# ⚡ Mix Énergétique Français - Application Streamlit

Application d'analyse du mix énergétique français avec projections RTE 2050 et simulateur d'électrolyse.

## 📁 Structure du Projet

```
mix_energetique/
├── app.py                  # Point d'entrée principal
├── config.py               # Configuration et constantes
├── requirements.txt        # Dépendances Python
├── README.md               # Ce fichier
│
├── utils/                  # Fonctions utilitaires
│   ├── __init__.py
│   ├── data_loader.py      # Chargement des données
│   └── calculations.py     # Fonctions de calcul
│
├── pages/                  # Pages de l'application
│   ├── __init__.py
│   ├── historique.py       # Page 1 : Analyse 2015-2024
│   ├── scenarios.py        # Page 2 : Scénarios RTE 2050
│   └── semaines_types.py   # Page 3 : Dimensionnement électrolyseurs
│
└── data/                   # Données (à ajouter)
    ├── historique/         # Fichiers eco2mix
    ├── scenarios/          # Fichiers RTE production/capacité
    └── semaines_types/     # Fichiers semaines types N03
```

## 🚀 Installation

```bash
# Cloner ou télécharger le projet
cd mix_energetique

# Installer les dépendances
pip install -r requirements.txt

# Lancer l'application
streamlit run app.py
```

## 📊 Page 1 : Historique (2015-2024)

Analyse du mix énergétique français basée sur les données éCO₂mix.

**Fonctionnalités :**
- Mix de production par filière (graphiques empilés)
- Part du nucléaire dans la production
- Facteur de charge nucléaire (avec/sans données Excel détaillées)
- Production vs Consommation
- Saisonnalité (complémentarité éolien/solaire)

**Fichier requis :**
```
data/historique/eco2mix-national-cons-def.csv
```

**Fichiers optionnels (FC nucléaire détaillé) :**
```
*ProductionGroupe*.xls(x)
*Centrales*reference*.xls(x)
```

## 🔮 Page 2 : Scénarios RTE 2050

Projections énergétiques et simulateur d'électrolyse.

**Fonctionnalités :**
- Comparaison des scénarios (M0, M1, M23, N1, N2, N03...)
- Capacités et production par filière
- Consommation sectorielle
- **Simulateur électrolyse** :
  - Plage d'années configurable
  - FC nucléaire ajustable
  - Calcul de l'excédent pour H₂
  - Conversion en tonnes d'hydrogène

**Fichiers requis :**
```
data/scenarios/rte2050-production_denergie_N03.xlsx
data/scenarios/rte2050-capacite_de_production_N03.xlsx
data/scenarios/rte2050-sectoriel.xlsx
```

## 📅 Page 3 : Semaines Types N03

**Dimensionnement des électrolyseurs** basé sur l'analyse des semaines types.

**Méthodologie (Cahier de Laboratoire) :**
1. Analyser les 4 semaines types RTE
2. Calculer le surplus horaire Δ(t) = Production - Consommation
3. **Exclure l'hiver froid** (semaine déficitaire)
4. Calculer la **moyenne des pics de surplus** des 3 semaines excédentaires

**Fonctionnalités :**
- Résultat & Dimensionnement (capacité cible en GW)
- Analyse du surplus Δ(t) avec graphiques
- Détail par semaine avec zoom sur le pic
- Simulation de l'impact du FC nucléaire

**Fichiers requis :**
```
data/semaines_types/rte2050-semaine-type_N03_hiver_froid.xlsx
data/semaines_types/rte2050-semaine-type_N03_hiver_peu_de_vent.xlsx
data/semaines_types/rte2050-semaine-type_N03_ete.xlsx
data/semaines_types/rte2050-semaine-type_N03_ete_peu_de_vent.xlsx
```

## 📐 Formules Clés

### Facteur de Charge
```
FC (%) = Production (TWh) / (Capacité (GW) × 8760h / 1000) × 100
```

### Surplus Horaire
```
Δ(t) = P_production(t) - P_consommation(t)
```

### Capacité Électrolyseurs
```
P_élec,cible = Moyenne(Δmax_hiver_peu_vent, Δmax_été, Δmax_été_peu_vent)
```

## 🔧 Configuration

Toutes les constantes sont dans `config.py` :
- Couleurs par filière
- Noms des scénarios
- Capacités de référence
- Chemins des fichiers

## 📈 Résultats Attendus

### Dimensionnement Électrolyseurs (Page 3)

| Semaine | Statut | Pic Δmax |
|---------|--------|----------|
| ❄️ Hiver froid | ❌ Exclu | ~6 GW |
| ❄️ Hiver peu de vent | ✅ Inclus | ~29 GW |
| ☀️ Été | ✅ Inclus | ~15 GW |
| ☀️ Été peu de vent | ✅ Inclus | ~15 GW |

**Capacité cible** : Moyenne des 3 semaines incluses ≈ **20 GW**

## 📚 Sources

- [RTE éCO₂mix](https://www.rte-france.com/eco2mix)
- [RTE Futurs Énergétiques 2050](https://www.rte-france.com/analyses-tendances-et-prospectives/bilan-previsionnel-2050-futurs-energetiques)

## 📝 Changelog

### v3.0 (Janvier 2025)
- Restructuration complète en modules
- Page 3 : Nouvelle méthodologie de dimensionnement
- Exclusion de l'hiver froid (semaine déficitaire)
- Calcul par moyenne des pics

### v2.0
- Ajout du simulateur électrolyse
- Interpolation step pour le nucléaire

### v1.0
- Version initiale
- Analyse historique et scénarios RTE
