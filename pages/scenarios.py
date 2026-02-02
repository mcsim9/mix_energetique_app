"""
🔮 Page 2 : Scénarios RTE 2050
==============================
Comparaison des scénarios, simulateur électrolyse.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from config import COULEURS, FILIERES_ORDRE, HEURES_PAR_AN
from utils.data_loader import detecter_scenarios, charger_scenario_rte, charger_consommation_sectorielle
from utils.calculations import interpoler, calculer_fc


def render():
    """Affiche la page des scénarios RTE 2050."""
    
    st.title("🔮 Scénarios RTE 2050 - Projections et Simulation")
    
    # Détecter les scénarios disponibles
    scenarios_dispo = detecter_scenarios()
    
    if not scenarios_dispo:
        st.error("❌ Aucun scénario RTE trouvé")
        st.info("Placez les fichiers `rte2050-production_*.xlsx` et `rte2050-capacite_*.xlsx` dans `data/scenarios/`")
        return
    
    # Sidebar - sélection des scénarios
    st.sidebar.header("📊 Scénarios")
    scenarios_selectionnes = st.sidebar.multiselect(
        "Scénarios à comparer",
        list(scenarios_dispo.keys()),
        default=[list(scenarios_dispo.keys())[0]],
        format_func=lambda x: scenarios_dispo[x]['nom']
    )
    
    if not scenarios_selectionnes:
        st.warning("Sélectionnez au moins un scénario")
        return
    
    # Charger les scénarios
    all_scenarios = {}
    for code in scenarios_selectionnes:
        scenario = scenarios_dispo[code]
        prod, capa, annees = charger_scenario_rte(
            scenario['fichier_production'], scenario['fichier_capacite']
        )
        if prod:
            all_scenarios[code] = {
                'nom': scenario['nom'],
                'production': prod,
                'capacite': capa,
                'annees': annees
            }
    
    # Charger consommation sectorielle
    conso_secteur, annees_conso = charger_consommation_sectorielle()
    
    # Onglets
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Comparaison",
        "⚡ Capacités & Production",
        "🏭 Consommation",
        "🎮 Simulateur Électrolyse"
    ])
    
    with tab1:
        _render_comparaison(all_scenarios)
    
    with tab2:
        _render_capacites_production(all_scenarios)
    
    with tab3:
        _render_consommation(conso_secteur)
    
    with tab4:
        _render_simulateur_electrolyse(all_scenarios, conso_secteur)


def _render_comparaison(all_scenarios):
    """Onglet comparaison des scénarios."""
    
    st.header("Comparaison des Scénarios")
    
    annees_plot = list(range(2019, 2061))
    
    fig_comp = go.Figure()
    for code, data in all_scenarios.items():
        total_par_annee = []
        for annee in annees_plot:
            total = sum(
                interpoler(data['production'].get(f, {2019: 0}), [annee]).get(annee, 0)
                for f in FILIERES_ORDRE if f in data['production']
            )
            total_par_annee.append(total)
        
        fig_comp.add_trace(go.Scatter(
            x=annees_plot, y=total_par_annee,
            name=data['nom'], mode='lines', line=dict(width=2)
        ))
    
    fig_comp.update_layout(
        title="Production totale par scénario (TWh)",
        xaxis_title="Année", yaxis_title="TWh",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=450
    )
    st.plotly_chart(fig_comp, use_container_width=True)
    
    # Mix comparé
    st.subheader("Mix énergétique par scénario")
    annee_comp = st.slider("Année", 2030, 2060, 2050, 5)
    
    cols = st.columns(len(all_scenarios))
    for col, (code, data) in zip(cols, all_scenarios.items()):
        with col:
            mix = {
                f: interpoler(data['production'].get(f, {2019: 0}), [annee_comp]).get(annee_comp, 0)
                for f in FILIERES_ORDRE if f in data['production']
            }
            mix_df = pd.Series(mix)
            mix_df = mix_df[mix_df > 0]
            
            fig_pie = go.Figure(data=[go.Pie(
                labels=mix_df.index, values=mix_df.values,
                marker_colors=[COULEURS.get(f, '#999') for f in mix_df.index],
                hole=0.3, textinfo='percent'
            )])
            fig_pie.update_layout(title=f"{code}", showlegend=False, height=300)
            st.plotly_chart(fig_pie, use_container_width=True)


def _render_capacites_production(all_scenarios):
    """Onglet capacités et production."""
    
    st.header("Capacités et Production")
    
    scenario_detail = st.selectbox(
        "Scénario à détailler",
        list(all_scenarios.keys()),
        format_func=lambda x: all_scenarios[x]['nom']
    )
    
    data = all_scenarios[scenario_detail]
    annees_interp = list(range(2019, 2061))
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_capa = go.Figure()
        for filiere in FILIERES_ORDRE:
            if filiere in data['capacite']:
                mode = 'step' if filiere == 'Nucléaire' else 'linear'
                interp = interpoler(data['capacite'][filiere], annees_interp, mode=mode)
                fig_capa.add_trace(go.Scatter(
                    x=annees_interp, y=[interp[a] for a in annees_interp],
                    name=filiere, stackgroup='one',
                    fillcolor=COULEURS.get(filiere, '#999'),
                    line=dict(width=0.5, color='white')
                ))
        fig_capa.update_layout(title="Capacités installées (GW)", height=400)
        st.plotly_chart(fig_capa, use_container_width=True)
    
    with col2:
        fig_prod = go.Figure()
        for filiere in FILIERES_ORDRE:
            if filiere in data['production']:
                mode = 'step' if filiere == 'Nucléaire' else 'linear'
                interp = interpoler(data['production'][filiere], annees_interp, mode=mode)
                fig_prod.add_trace(go.Scatter(
                    x=annees_interp, y=[interp[a] for a in annees_interp],
                    name=filiere, stackgroup='one',
                    fillcolor=COULEURS.get(filiere, '#999'),
                    line=dict(width=0.5, color='white')
                ))
        fig_prod.update_layout(title="Production (TWh)", height=400)
        st.plotly_chart(fig_prod, use_container_width=True)


def _render_consommation(conso_secteur):
    """Onglet consommation sectorielle."""
    
    st.header("🏭 Évolution de la Consommation")
    
    if conso_secteur is None:
        st.warning("Fichier rte2050-sectoriel.xlsx non trouvé")
        st.info("Placez le fichier dans `data/scenarios/`")
        return
    
    df_conso = pd.DataFrame(conso_secteur)
    df_conso.index = pd.to_numeric(df_conso.index, errors='coerce')
    df_conso = df_conso.dropna().sort_index()
    df_conso = df_conso.loc[2015:2050]
    
    secteurs_plot = [s for s in df_conso.columns 
                     if s not in ['Total', 'Total_sans_H2'] and df_conso[s].sum() > 0]
    
    fig_conso = go.Figure()
    for secteur in secteurs_plot:
        fig_conso.add_trace(go.Scatter(
            x=df_conso.index, y=df_conso[secteur],
            name=secteur, stackgroup='one',
            fillcolor=COULEURS.get(secteur, '#999'),
            line=dict(width=0.5, color='white')
        ))
    
    fig_conso.add_vline(x=2024.5, line_dash="dash", line_color="black")
    fig_conso.update_layout(title="Consommation par secteur (TWh)", height=500)
    st.plotly_chart(fig_conso, use_container_width=True)
    
    # Focus transports et H2
    col1, col2 = st.columns(2)
    
    with col1:
        if 'Transports' in df_conso.columns:
            fig_trans = go.Figure()
            fig_trans.add_trace(go.Scatter(
                x=df_conso.index, y=df_conso['Transports'],
                fill='tozeroy', fillcolor='rgba(231, 76, 60, 0.3)',
                line=dict(color=COULEURS['Transports'], width=2)
            ))
            fig_trans.update_layout(title="🚗 Transports (TWh)", height=300)
            st.plotly_chart(fig_trans, use_container_width=True)
    
    with col2:
        if 'Électrolyse' in df_conso.columns:
            fig_h2 = go.Figure()
            fig_h2.add_trace(go.Scatter(
                x=df_conso.index, y=df_conso['Électrolyse'],
                fill='tozeroy', fillcolor='rgba(26, 188, 156, 0.3)',
                line=dict(color=COULEURS['Électrolyse'], width=2)
            ))
            fig_h2.update_layout(title="⚗️ Hydrogène prévu RTE (TWh)", height=300)
            st.plotly_chart(fig_h2, use_container_width=True)


def _render_simulateur_electrolyse(all_scenarios, conso_secteur):
    """Onglet simulateur électrolyse."""
    
    st.header("🎮 Simulateur : Électricité Excédentaire pour l'Électrolyse")
    
    st.markdown("""
    **Principe** : En augmentant le facteur de charge du nucléaire, on produit plus d'électricité.
    Cet excédent peut être utilisé pour produire de l'**hydrogène par électrolyse**.
    
    ⚠️ **La consommation utilisée exclut l'électrolyse** (car c'est ce qu'on veut alimenter avec l'excédent).
    """)
    
    st.markdown("---")
    
    # Sélection scénario
    scenario_sim = st.selectbox(
        "Scénario de base",
        list(all_scenarios.keys()),
        format_func=lambda x: all_scenarios[x]['nom'],
        key='sim_scenario'
    )
    
    data = all_scenarios[scenario_sim]
    
    # Plage d'années
    col1, col2 = st.columns(2)
    with col1:
        annee_debut = st.slider("Année de début", 2025, 2055, 2030, 5)
    with col2:
        annee_fin_sim = st.slider("Année de fin", annee_debut + 5, 2060, 2050, 5)
    
    annees_sim = list(range(annee_debut, annee_fin_sim + 1))
    
    st.markdown("---")
    
    # FC simulé
    if 'Nucléaire' in data['production'] and 'Nucléaire' in data['capacite']:
        fc_base_list = []
        for annee in annees_sim:
            prod = interpoler(data['production']['Nucléaire'], [annee], mode='step')[annee]
            capa = interpoler(data['capacite']['Nucléaire'], [annee], mode='step')[annee]
            if capa > 0:
                fc_base_list.append(calculer_fc(prod, capa))
        fc_base_moyen = np.mean(fc_base_list) if fc_base_list else 70
    else:
        fc_base_moyen = 70
    
    col1, col2 = st.columns([2, 1])
    with col1:
        fc_simule = st.slider(
            "🔧 Facteur de charge nucléaire simulé (%)",
            min_value=50.0, max_value=90.0, value=75.0, step=1.0,
            help="FC de référence hors crise historique : ~75%"
        )
    with col2:
        st.metric("FC moyen du scénario", f"{fc_base_moyen:.1f}%")
    
    st.markdown("---")
    
    # Calculs année par année
    resultats = []
    
    for annee in annees_sim:
        # Capacité nucléaire
        capa_nuc = interpoler(data['capacite']['Nucléaire'], [annee], mode='step')[annee] if 'Nucléaire' in data['capacite'] else 0
        
        # Production nucléaire scénario
        prod_nuc_base = interpoler(data['production']['Nucléaire'], [annee], mode='step')[annee] if 'Nucléaire' in data['production'] else 0
        
        # Production nucléaire simulée
        prod_nuc_sim = capa_nuc * (fc_simule / 100) * HEURES_PAR_AN / 1000
        
        # Gain nucléaire
        gain_nuc = prod_nuc_sim - prod_nuc_base
        
        # Production autres filières
        prod_autres = sum(
            interpoler(data['production'].get(f, {2019: 0}), [annee]).get(annee, 0)
            for f in FILIERES_ORDRE if f != 'Nucléaire' and f in data['production']
        )
        
        # Production totale simulée
        prod_totale_sim = prod_nuc_sim + prod_autres
        
        # Consommation SANS électrolyse
        if conso_secteur and 'Total_sans_H2' in conso_secteur:
            conso_sans_h2 = interpoler(conso_secteur['Total_sans_H2'], [annee])[annee]
        else:
            conso_sans_h2 = 500
        
        # Électrolyse prévue RTE
        if conso_secteur and 'Électrolyse' in conso_secteur:
            electrolyse_rte = interpoler(conso_secteur['Électrolyse'], [annee])[annee]
        else:
            electrolyse_rte = 0
        
        # Excédent
        excedent = prod_totale_sim - conso_sans_h2
        
        resultats.append({
            'Année': annee,
            'Capacité_Nuc_GW': capa_nuc,
            'Prod_Nuc_Base': prod_nuc_base,
            'Prod_Nuc_Sim': prod_nuc_sim,
            'Gain_Nuc': gain_nuc,
            'Prod_Autres': prod_autres,
            'Prod_Totale_Sim': prod_totale_sim,
            'Conso_sans_H2': conso_sans_h2,
            'Electrolyse_RTE': electrolyse_rte,
            'Excedent_pour_H2': max(excedent, 0)
        })
    
    df_resultats = pd.DataFrame(resultats)
    
    # Métriques globales
    st.subheader("📊 Résultats sur la période")
    
    total_excedent = df_resultats['Excedent_pour_H2'].sum()
    total_electrolyse_rte = df_resultats['Electrolyse_RTE'].sum()
    total_gain_nuc = df_resultats['Gain_Nuc'].sum()
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Période", f"{annee_debut}-{annee_fin_sim}")
    col2.metric("Gain production nucléaire", f"{total_gain_nuc:.0f} TWh", f"sur {len(annees_sim)} ans")
    col3.metric("Excédent total pour H₂", f"{total_excedent:.0f} TWh", "Disponible pour électrolyse")
    col4.metric("Électrolyse prévue RTE", f"{total_electrolyse_rte:.0f} TWh", "Comparaison")
    
    # Graphique énergie disponible
    st.subheader("⚗️ Énergie disponible pour l'électrolyse par année")
    
    fig_h2 = go.Figure()
    
    fig_h2.add_trace(go.Bar(
        x=df_resultats['Année'],
        y=df_resultats['Excedent_pour_H2'],
        name=f'Excédent simulé (FC={fc_simule:.0f}%)',
        marker_color=COULEURS['Électrolyse'],
        text=[f"{v:.0f}" for v in df_resultats['Excedent_pour_H2']],
        textposition='outside'
    ))
    
    fig_h2.add_trace(go.Scatter(
        x=df_resultats['Année'],
        y=df_resultats['Electrolyse_RTE'],
        name='Électrolyse prévue RTE',
        mode='lines+markers',
        line=dict(color='#e74c3c', width=3, dash='dash'),
        marker=dict(size=8)
    ))
    
    fig_h2.update_layout(
        title=f"Énergie disponible pour l'électrolyse (FC nucléaire = {fc_simule:.0f}%)",
        xaxis_title="Année", yaxis_title="TWh",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=500, barmode='group'
    )
    st.plotly_chart(fig_h2, use_container_width=True)
    
    # Graphique balance
    st.subheader("📈 Balance Production / Consommation (hors électrolyse)")
    
    fig_balance = go.Figure()
    
    fig_balance.add_trace(go.Scatter(
        x=df_resultats['Année'], y=df_resultats['Prod_Totale_Sim'],
        name='Production totale simulée',
        fill='tozeroy', fillcolor='rgba(39, 174, 96, 0.3)',
        line=dict(color='#27ae60', width=2)
    ))
    
    fig_balance.add_trace(go.Scatter(
        x=df_resultats['Année'], y=df_resultats['Conso_sans_H2'],
        name='Consommation (hors électrolyse)',
        line=dict(color='#2c3e50', width=3)
    ))
    
    fig_balance.add_trace(go.Scatter(
        x=df_resultats['Année'], y=df_resultats['Conso_sans_H2'],
        fill='tonexty', fillcolor='rgba(26, 188, 156, 0.4)',
        line=dict(width=0),
        name='Excédent → Électrolyse', showlegend=True
    ))
    
    fig_balance.update_layout(
        title="Production vs Consommation",
        xaxis_title="Année", yaxis_title="TWh", height=450
    )
    st.plotly_chart(fig_balance, use_container_width=True)
    
    # Tableau détaillé
    st.subheader("📋 Détail par année")
    
    df_display = df_resultats.copy()
    df_display.columns = ['Année', 'Capacité Nuc (GW)', 'Prod Nuc RTE (TWh)', 
                          'Prod Nuc Simulée (TWh)', 'Gain Nuc (TWh)', 
                          'Prod Autres (TWh)', 'Prod Totale (TWh)',
                          'Conso hors H₂ (TWh)', 'H₂ prévu RTE (TWh)', 
                          'Dispo pour H₂ (TWh)']
    
    st.dataframe(df_display.style.format({
        'Capacité Nuc (GW)': '{:.1f}',
        'Prod Nuc RTE (TWh)': '{:.0f}',
        'Prod Nuc Simulée (TWh)': '{:.0f}',
        'Gain Nuc (TWh)': '{:+.0f}',
        'Prod Autres (TWh)': '{:.0f}',
        'Prod Totale (TWh)': '{:.0f}',
        'Conso hors H₂ (TWh)': '{:.0f}',
        'H₂ prévu RTE (TWh)': '{:.0f}',
        'Dispo pour H₂ (TWh)': '{:.0f}'
    }))
    
    # Analyse
    st.markdown("---")
    st.subheader("💡 Analyse")
    
    if total_electrolyse_rte > 0:
        if total_excedent >= total_electrolyse_rte:
            st.success(f"""
            ✅ **Avec un FC de {fc_simule:.0f}%**, l'excédent de production couvre **{total_excedent/total_electrolyse_rte*100:.0f}%** 
            des besoins d'électrolyse prévus par RTE sur la période {annee_debut}-{annee_fin_sim}.
            
            - **Excédent total** : {total_excedent:.0f} TWh
            - **Électrolyse RTE** : {total_electrolyse_rte:.0f} TWh
            - **Surplus** : {total_excedent - total_electrolyse_rte:.0f} TWh (export possible)
            """)
        else:
            st.warning(f"""
            ⚠️ **Avec un FC de {fc_simule:.0f}%**, l'excédent ne couvre que **{total_excedent/total_electrolyse_rte*100:.0f}%** 
            des besoins d'électrolyse prévus par RTE.
            
            - **Excédent total** : {total_excedent:.0f} TWh
            - **Électrolyse RTE** : {total_electrolyse_rte:.0f} TWh
            - **Déficit** : {total_electrolyse_rte - total_excedent:.0f} TWh
            """)
    
    # Conversion en H2
    st.markdown("---")
    st.subheader("⚗️ Conversion en Hydrogène")
    
    kwh_par_kg_h2 = 50
    h2_production_kt = total_excedent * 1e9 / kwh_par_kg_h2 / 1e6
    
    st.metric("Production H₂ potentielle", f"{h2_production_kt:.0f} kt", 
              f"sur {annee_fin_sim - annee_debut} ans")
    
    st.info(f"""
    **Hypothèses :**
    - Rendement électrolyse : ~65% (50 kWh/kg H₂)
    - {total_excedent:.0f} TWh d'électricité → **{h2_production_kt:.0f} kilotonnes d'H₂**
    - Soit **{h2_production_kt/(annee_fin_sim - annee_debut):.0f} kt/an** en moyenne
    """)
