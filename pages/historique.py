"""
📊 Page 1 : Analyse Historique (2015-2024)
==========================================
Mix énergétique, facteur de charge nucléaire, saisonnalité.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from config import COULEURS, CAPACITES_REF, FILIERES_HISTORIQUE
from utils.data_loader import charger_donnees_historiques, charger_donnees_nucleaire_excel
from utils.calculations import calculer_fc


def render():
    """Affiche la page d'analyse historique."""
    
    st.title("📊 Analyse Historique du Mix Énergétique (2015-2024)")
    
    # Chargement des données
    prod_TWh, conso_TWh, monthly, df = charger_donnees_historiques()
    fc_nucleaire_excel, df_nuke_detail, ref_nuke = charger_donnees_nucleaire_excel()
    
    if prod_TWh is None:
        st.error("❌ Fichier eco2mix-national-cons-def.csv non trouvé")
        st.info("Placez le fichier dans `data/historique/`")
        return
    
    # Onglets
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Mix Énergétique",
        "⚡ Facteur de Charge Nucléaire",
        "📈 Production vs Consommation",
        "🌡️ Saisonnalité"
    ])
    
    with tab1:
        _render_mix_energetique(prod_TWh)
    
    with tab2:
        _render_facteur_charge(prod_TWh, fc_nucleaire_excel)
    
    with tab3:
        _render_production_vs_consommation(prod_TWh, conso_TWh)
    
    with tab4:
        _render_saisonnalite(monthly)


def _render_mix_energetique(prod_TWh):
    """Onglet Mix énergétique."""
    
    st.header("Mix de Production Électrique")
    
    filieres_plot = FILIERES_HISTORIQUE
    
    # Graphique barres empilées
    fig = go.Figure()
    for fil in filieres_plot:
        if fil in prod_TWh.columns:
            fig.add_trace(go.Bar(
                x=prod_TWh.index, y=prod_TWh[fil],
                name=fil, marker_color=COULEURS.get(fil, '#999')
            ))
    
    fig.update_layout(
        barmode='stack',
        title="Production électrique par filière (TWh)",
        xaxis_title="Année", yaxis_title="TWh",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=500
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Part nucléaire et comparaison
    col1, col2 = st.columns(2)
    
    with col1:
        part_nuc = prod_TWh['Nucléaire'] / prod_TWh['Total'] * 100
        fig_nuc = go.Figure()
        colors = ['#e74c3c' if y in [2020, 2021] else '#e67e22' if y == 2022 else '#27ae60' 
                  for y in part_nuc.index]
        fig_nuc.add_trace(go.Bar(x=part_nuc.index, y=part_nuc.values, marker_color=colors))
        fig_nuc.add_hline(y=part_nuc.mean(), line_dash="dash", 
                         annotation_text=f"Moyenne: {part_nuc.mean():.1f}%")
        fig_nuc.update_layout(title="Part du nucléaire (%)", height=350)
        st.plotly_chart(fig_nuc, use_container_width=True)
    
    with col2:
        fig_comp = go.Figure()
        fig_comp.add_trace(go.Scatter(
            x=prod_TWh.index, y=prod_TWh['Nucléaire'],
            name='Nucléaire', mode='lines+markers',
            line=dict(color=COULEURS['Nucléaire'], width=3)
        ))
        fig_comp.add_trace(go.Scatter(
            x=prod_TWh.index, y=prod_TWh['Renouvelables'],
            name='Renouvelables', mode='lines+markers',
            line=dict(color='#27ae60', width=3)
        ))
        fig_comp.update_layout(title="Nucléaire vs Renouvelables (TWh)", height=350)
        st.plotly_chart(fig_comp, use_container_width=True)
    
    # Camemberts
    st.subheader("Répartition du mix")
    cols = st.columns(3)
    for col, annee in zip(cols, [2015, 2019, 2024]):
        with col:
            if annee in prod_TWh.index:
                data = prod_TWh.loc[annee, filieres_plot]
                fig_pie = go.Figure(data=[go.Pie(
                    labels=data.index, values=data.values,
                    marker_colors=[COULEURS.get(f, '#999') for f in data.index],
                    hole=0.3
                )])
                fig_pie.update_layout(title=f"{annee}", showlegend=False, height=280)
                st.plotly_chart(fig_pie, use_container_width=True)


def _render_facteur_charge(prod_TWh, fc_nucleaire_excel):
    """Onglet Facteur de charge nucléaire."""
    
    st.header("⚡ Facteur de Charge du Parc Nucléaire")
    
    # Source des données
    if fc_nucleaire_excel is not None:
        st.success("✅ Données Excel de production par groupe chargées")
        df_fc = fc_nucleaire_excel.set_index('annee')
        source_data = "Excel (production par réacteur)"
    else:
        st.info("ℹ️ Fichiers Excel non trouvés - Calcul à partir d'eco2mix et capacités de référence")
        fc_data = []
        for annee in prod_TWh.index:
            prod = prod_TWh.loc[annee, 'Nucléaire']
            capa = CAPACITES_REF['Nucléaire'].get(annee, 63)
            fc = calculer_fc(prod, capa)
            fc_data.append({'annee': annee, 'prod_TWh': prod, 'capacite_GW': capa, 'fc_mean': fc})
        df_fc = pd.DataFrame(fc_data).set_index('annee')
        source_data = "eco2mix + capacités de référence"
    
    st.caption(f"Source : {source_data}")
    
    # Graphique FC
    fig_fc = go.Figure()
    
    colors = ['#e74c3c' if y in [2020, 2021] else '#e67e22' if y == 2022 else '#27ae60' 
              for y in df_fc.index]
    
    fc_values = df_fc['fc_mean'] * 100 if df_fc['fc_mean'].max() < 1.5 else df_fc['fc_mean']
    
    fig_fc.add_trace(go.Bar(
        x=df_fc.index, y=fc_values,
        marker_color=colors,
        text=[f"{v:.1f}%" for v in fc_values],
        textposition='outside'
    ))
    
    fc_moyen = fc_values.mean()
    fc_hors_crise = fc_values[~fc_values.index.isin([2020, 2021, 2022])].mean()
    
    fig_fc.add_hline(y=fc_moyen, line_dash="dash", line_color="#2c3e50",
                    annotation_text=f"Moyenne totale: {fc_moyen:.1f}%")
    fig_fc.add_hline(y=fc_hors_crise, line_dash="dot", line_color="#27ae60",
                    annotation_text=f"Hors crise: {fc_hors_crise:.1f}%")
    
    fig_fc.add_vrect(x0=2019.5, x1=2022.5, fillcolor="red", opacity=0.1,
                    annotation_text="Période de crise")
    
    fig_fc.update_layout(
        title="Évolution du Facteur de Charge Nucléaire (hors Fessenheim)",
        xaxis_title="Année", yaxis_title="Facteur de charge (%)",
        yaxis_range=[0, 100], height=500
    )
    st.plotly_chart(fig_fc, use_container_width=True)
    
    # Métriques
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("FC Moyen (total)", f"{fc_moyen:.1f}%")
    col2.metric("FC Hors crise", f"{fc_hors_crise:.1f}%", f"+{fc_hors_crise-fc_moyen:.1f} pts")
    col3.metric("FC Min (2022)", f"{fc_values.min():.1f}%", "Corrosion")
    col4.metric("FC Max", f"{fc_values.max():.1f}%")
    
    # Tableau
    st.subheader("📋 Détail par année")
    df_display = df_fc.copy()
    df_display['Statut'] = df_display.index.map(
        lambda y: '🔴 COVID' if y in [2020, 2021] else '🟠 Corrosion' if y == 2022 else '🟢 Normal'
    )
    st.dataframe(df_display)
    
    st.info(f"""
    **Facteur de charge de référence (hors crise)** : **{fc_hors_crise:.1f}%**
    
    C'est cette valeur qui représente la performance "normale" du parc nucléaire français.
    """)


def _render_production_vs_consommation(prod_TWh, conso_TWh):
    """Onglet Production vs Consommation."""
    
    st.header("📈 Production vs Consommation")
    
    fig_comp = go.Figure()
    fig_comp.add_trace(go.Scatter(
        x=prod_TWh.index, y=prod_TWh['Total'],
        name='Production totale', mode='lines+markers',
        line=dict(color='#27ae60', width=3), fill='tozeroy',
        fillcolor='rgba(39, 174, 96, 0.2)'
    ))
    fig_comp.add_trace(go.Scatter(
        x=conso_TWh.index, y=conso_TWh.values,
        name='Consommation', mode='lines+markers',
        line=dict(color='#2c3e50', width=3)
    ))
    fig_comp.update_layout(title="Production vs Consommation (TWh)", height=450)
    st.plotly_chart(fig_comp, use_container_width=True)
    
    # Gap nucléaire
    st.subheader("Couverture nucléaire de la consommation")
    
    gap_data = pd.DataFrame({
        'Nucléaire': prod_TWh['Nucléaire'],
        'Consommation': conso_TWh,
        'Gap': conso_TWh - prod_TWh['Nucléaire'],
        'Couverture (%)': prod_TWh['Nucléaire'] / conso_TWh * 100
    })
    
    fig_gap = go.Figure()
    fig_gap.add_trace(go.Scatter(
        x=gap_data.index, y=gap_data['Nucléaire'],
        name='Nucléaire', fill='tozeroy',
        fillcolor='rgba(231, 76, 60, 0.6)', line=dict(color='#c0392b')
    ))
    fig_gap.add_trace(go.Scatter(
        x=gap_data.index, y=gap_data['Consommation'],
        name='Consommation', fill='tonexty',
        fillcolor='rgba(52, 152, 219, 0.4)', line=dict(color='#2c3e50', width=3)
    ))
    fig_gap.update_layout(title="Nucléaire vs Consommation : le gap à combler", height=450)
    st.plotly_chart(fig_gap, use_container_width=True)
    
    moy_couv = gap_data['Couverture (%)'].mean()
    col1, col2, col3 = st.columns(3)
    col1.metric("Couverture moyenne", f"{moy_couv:.1f}%")
    col2.metric("Gap moyen", f"{gap_data['Gap'].mean():.0f} TWh/an")
    if 2022 in gap_data.index:
        col3.metric("Gap 2022", f"{gap_data.loc[2022, 'Gap']:.0f} TWh", "Record")


def _render_saisonnalite(monthly):
    """Onglet Saisonnalité."""
    
    st.header("🌡️ Saisonnalité de la Production")
    
    monthly_avg = monthly.groupby('mois').mean()
    
    fig_saison = go.Figure()
    for fil in ['Nucléaire', 'Éolien', 'Solaire', 'Hydraulique']:
        if fil in monthly_avg.columns:
            fig_saison.add_trace(go.Scatter(
                x=monthly_avg.index, y=monthly_avg[fil],
                name=fil, mode='lines+markers',
                line=dict(color=COULEURS.get(fil, '#999'), width=2)
            ))
    
    fig_saison.update_layout(
        title="Production mensuelle moyenne par filière (TWh)",
        xaxis=dict(tickmode='array', tickvals=list(range(1, 13)),
                  ticktext=['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 
                           'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc']),
        height=450
    )
    st.plotly_chart(fig_saison, use_container_width=True)
    
    st.info("""
    **Observations** :
    - ☀️ **Solaire** : Pic en été, creux en hiver
    - 💨 **Éolien** : Plus fort en hiver
    - 💧 **Hydraulique** : Pic au printemps (fonte des neiges)
    - ⚛️ **Nucléaire** : Module sa production selon la demande
    """)
