"""
Utils - Fonctions utilitaires
"""
from utils.data_loader import (
    charger_donnees_historiques,
    charger_donnees_nucleaire_excel,
    detecter_scenarios,
    charger_scenario_rte,
    charger_consommation_sectorielle,
    charger_semaine_type
)

from utils.calculations import (
    interpoler,
    interpoler_filiere,
    calculer_fc
)
