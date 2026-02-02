"""
⚡ Mix Énergétique Français - Configuration
==========================================
Toutes les constantes et paramètres de l'application.
"""

# =============================================================================
# COULEURS PAR FILIÈRE
# =============================================================================
COULEURS = {
    # Production
    'Nucléaire': '#e74c3c',
    'Hydraulique': '#3498db',
    'Éolien terrestre': '#1abc9c',
    'Éolien en mer': '#0984e3',
    'Éolien': '#1abc9c',
    'Photovoltaïque': '#f1c40f',
    'Solaire': '#f1c40f',
    'Bioénergies': '#27ae60',
    'Thermique': '#95a5a6',
    'Gaz': '#f39c12',
    'Charbon': '#2c3e50',
    'Fioul': '#7f8c8d',
    'Énergies marines': '#6c5ce7',
    # Consommation
    'Consommation': '#2c3e50',
    'Résidentiel': '#3498db',
    'Transports': '#e74c3c',
    'Industrie': '#f39c12',
    'Tertiaire': '#9b59b6',
    'Agriculture': '#27ae60',
    'Électrolyse': '#1abc9c',
    # Autres
    'Excédent': '#27ae60',
    'Déficit': '#e74c3c',
    'Autres': '#9b59b6'
}

# =============================================================================
# NOMS DES SCÉNARIOS RTE
# =============================================================================
NOMS_SCENARIOS = {
    'M0': 'M0 - 100% Renouvelables',
    'M1': 'M1 - Sortie progressive nucléaire',
    'M23': 'M23 - Nouveau nucléaire limité',
    'N1': 'N1 - Nouveau nucléaire (EPR2)',
    'N2': 'N2 - Nouveau nucléaire + SMR',
    'N03': 'N03 - Trajectoire de référence',
    'N0': 'N0 - Prolongation parc existant'
}

# =============================================================================
# SEMAINES TYPES N03
# =============================================================================
SEMAINES_TYPES = {
    'hiver_froid': {
        'nom': '❄️ Hiver froid',
        'fichier': 'data/semaines_types/rte2050-semaine-type_N03_hiver_froid.xlsx'
    },
    'hiver_peu_vent': {
        'nom': '❄️ Hiver peu de vent',
        'fichier': 'data/semaines_types/rte2050-semaine-type_N03_hiver_peu_de_vent.xlsx'
    },
    'ete': {
        'nom': '☀️ Été',
        'fichier': 'data/semaines_types/rte2050-semaine-type_N03_ete.xlsx'
    },
    'ete_peu_vent': {
        'nom': '☀️ Été peu de vent',
        'fichier': 'data/semaines_types/rte2050-semaine-type_N03_ete_peu_de_vent.xlsx'
    }
}

# =============================================================================
# PARAMÈTRES NUCLÉAIRE
# =============================================================================
# Capacité nucléaire N03 en 2050 (GW) - Source: RTE Futurs Énergétiques 2050
CAPACITE_NUCLEAIRE_2050 = 52.0  # GW

# FC nucléaire N03 en 2050 (339 TWh / (52 GW × 8760h))
FC_NUCLEAIRE_N03_2050 = 74.4  # %

# Heures par an
HEURES_PAR_AN = 8760

# =============================================================================
# ORDRE DES FILIÈRES POUR L'AFFICHAGE
# =============================================================================
FILIERES_ORDRE = [
    'Nucléaire', 'Hydraulique', 'Éolien terrestre', 'Éolien en mer',
    'Photovoltaïque', 'Bioénergies', 'Thermique', 'Énergies marines'
]

FILIERES_HISTORIQUE = [
    'Nucléaire', 'Hydraulique', 'Éolien', 'Solaire', 'Bioénergies', 'Thermique'
]

# =============================================================================
# CAPACITÉS DE RÉFÉRENCE HISTORIQUES (GW)
# =============================================================================
CAPACITES_REF = {
    'Nucléaire': {
        2015: 63.1, 2016: 63.1, 2017: 63.1, 2018: 63.1, 2019: 63.1,
        2020: 61.4, 2021: 61.4, 2022: 61.4, 2023: 61.4, 2024: 61.4
    },
    'Hydraulique': {y: 25.5 for y in range(2015, 2025)},
    'Éolien': {
        2015: 10.3, 2016: 11.7, 2017: 13.5, 2018: 15.1, 2019: 16.5,
        2020: 17.6, 2021: 18.8, 2022: 20.6, 2023: 22.0, 2024: 23.5
    },
    'Solaire': {
        2015: 6.2, 2016: 7.1, 2017: 8.0, 2018: 8.9, 2019: 9.9,
        2020: 10.9, 2021: 13.1, 2022: 15.7, 2023: 18.0, 2024: 20.5
    },
    'Bioénergies': {y: 2.1 for y in range(2015, 2025)},
    'Thermique': {
        2015: 20.0, 2016: 19.0, 2017: 18.5, 2018: 18.0, 2019: 17.5,
        2020: 16.5, 2021: 15.5, 2022: 14.5, 2023: 13.5, 2024: 12.5
    }
}

# =============================================================================
# CHEMINS DES FICHIERS DE DONNÉES
# =============================================================================
CHEMIN_HISTORIQUE = 'data/historique/'
CHEMIN_SCENARIOS = 'data/scenarios/'
CHEMIN_SEMAINES_TYPES = 'data/semaines_types/'

# Fichier eco2mix
FICHIER_ECO2MIX = 'data/historique/eco2mix-national-cons-def.csv'

# Fichier consommation sectorielle
FICHIER_SECTORIEL = 'data/scenarios/rte2050-sectoriel.xlsx'
