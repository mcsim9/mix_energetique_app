"""
⚡ Mix Énergétique Français - Application Multi-Pages
=====================================================

Application Streamlit pour l'analyse du mix énergétique français
et les projections RTE 2050.

Pages :
    1. 📊 Historique (2015-2024) : Analyse du mix énergétique passé
    2. 🔮 Scénarios RTE 2050 : Projections et simulateur électrolyse
    3. 📅 Semaines Types : Dimensionnement des électrolyseurs

Structure :
    mix_energetique/
    ├── app.py              # Ce fichier - Point d'entrée
    ├── config.py           # Configuration et constantes
    ├── requirements.txt
    ├── README.md
    ├── utils/
    │   ├── data_loader.py  # Chargement des données
    │   └── calculations.py # Fonctions de calcul
    ├── pages/
    │   ├── historique.py   # Page 1
    │   ├── scenarios.py    # Page 2
    │   └── semaines_types.py # Page 3
    └── data/
        ├── historique/     # eco2mix-national-cons-def.csv
        ├── scenarios/      # rte2050-*.xlsx
        └── semaines_types/ # rte2050-semaine-type_*.xlsx

Usage:
    streamlit run app.py

Auteur: Maximum
Date: Janvier 2025
"""

import streamlit as st

# Configuration de la page (doit être en premier)
st.set_page_config(
    page_title="Mix Énergétique France",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Import des pages
from pages import historique, scenarios, semaines_types


def main():
    """Point d'entrée principal de l'application."""
    
    # Sidebar - Navigation
    st.sidebar.title("⚡ Mix Énergétique France")
    
    page = st.sidebar.radio(
        "Navigation",
        [
            "📊 Historique (2015-2024)",
            "🔮 Scénarios RTE 2050",
            "📅 Semaines Types N03"
        ],
        index=0
    )
    
    # Affichage de la page sélectionnée
    if page == "📊 Historique (2015-2024)":
        historique.render()
    
    elif page == "🔮 Scénarios RTE 2050":
        scenarios.render()
    
    elif page == "📅 Semaines Types N03":
        semaines_types.render()
    
    # Footer
    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    **Sources :**
    - [RTE éCO₂mix](https://www.rte-france.com/eco2mix)
    - [RTE Futurs Énergétiques 2050](https://www.rte-france.com/analyses-tendances-et-prospectives/bilan-previsionnel-2050-futurs-energetiques)
    """)
    
    st.sidebar.markdown("---")
    st.sidebar.caption("v3.0 - Janvier 2025")


if __name__ == "__main__":
    main()
