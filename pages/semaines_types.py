"""
📅 Page 3 : Semaines Types N03 - Dimensionnement Électrolyseurs
===============================================================
Méthodologie : Moyenne des pics de surplus des semaines EXCÉDENTAIRES
               (exclusion de l'hiver froid - semaine déficitaire)
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import COULEURS, SEMAINES_TYPES, CAPACITE_NUCLEAIRE_2050
from utils.data_loader import charger_semaine_type


def render():
    """Affiche la page de dimensionnement des électrolyseurs."""
    
    st.title("📅 Dimensionnement des Électrolyseurs - Scénario N03 (2050)")
    
    st.markdown("""
    ### 🎯 Objectif
    
    Déterminer quelle **puissance d'électrolyseurs** installer sur le parc nucléaire français 
    pour valoriser les excédents de production électrique à l'horizon 2050.
    
    ### 📐 Méthodologie
    
    1. Analyser les **4 semaines types** RTE (conditions météo contrastées)
    2. Calculer le **surplus horaire** : Δ(t) = Production(t) - Consommation(t)
    3. **Exclure l'hiver froid** (semaine déficitaire, non représentative)
    4. Calculer la **moyenne des pics de surplus** des 3 semaines excédentaires
    
    > ⚠️ *Un dimensionnement sur le maximum absolu entraînerait un surdimensionnement coûteux 
    > pour des pics rares. L'approche par moyenne est plus réaliste.*
    """)
    
    # Vérifier si les fichiers existent
    fichiers_manquants = []
    for code, info in SEMAINES_TYPES.items():
        if not os.path.exists(info['fichier']):
            # Essayer le chemin alternatif
            fichier_alt = os.path.basename(info['fichier'])
            if not os.path.exists(fichier_alt):
                fichiers_manquants.append(info['fichier'])
    
    if fichiers_manquants:
        st.error(f"❌ Fichiers manquants : {', '.join(fichiers_manquants)}")
        st.info("Placez les fichiers `rte2050-semaine-type_N03_*.xlsx` dans `data/semaines_types/`")
        return
    
    # Charger toutes les semaines types
    donnees = _charger_toutes_semaines()
    
    if not donnees:
        return
    
    # Onglets
    tab1, tab2, tab3, tab4 = st.tabs([
        "🎯 Résultat & Dimensionnement",
        "📈 Analyse Surplus Δ(t)",
        "🔍 Détail par Semaine",
        "⚡ Simulation FC"
    ])
    
    with tab1:
        _render_resultat_dimensionnement(donnees)
    
    with tab2:
        _render_analyse_surplus(donnees)
    
    with tab3:
        _render_detail_semaine(donnees)
    
    with tab4:
        _render_simulation_fc(donnees)


def _charger_toutes_semaines():
    """Charge et analyse toutes les semaines types."""
    donnees = {}
    
    for code, info in SEMAINES_TYPES.items():
        df = charger_semaine_type(info['fichier'])
        if df is None:
            continue
        
        # Calculs
        df['autres'] = df['autresproductionsfatalesdechetsbiomassebiogazhydroliennes']
        df['prod_totale'] = df['nucleaire'] + df['eolien'] + df['solaire'] + df['hydraulique'] + df['autres']
        df['conso_abs'] = abs(df['consommation'])
        df['surplus'] = df['prod_totale'] - df['conso_abs']
        
        # FC nucléaire
        fc = (df['nucleaire'].mean() / CAPACITE_NUCLEAIRE_2050) * 100
        
        # Heure de pic de surplus
        idx_max = df['surplus'].idxmax()
        row_max = df.loc[idx_max]
        
        # Statistiques
        heures_excedent = (df['surplus'] > 0).sum()
        energie_excedent = df[df['surplus'] > 0]['surplus'].sum() / 1000
        
        donnees[code] = {
            'nom': info['nom'],
            'code': code,
            'df': df,
            'fc': fc,
            'stats': {
                'nuc_moy': df['nucleaire'].mean(),
                'nuc_max': df['nucleaire'].max(),
                'eol_moy': df['eolien'].mean(),
                'eol_max': df['eolien'].max(),
                'sol_moy': df['solaire'].mean(),
                'sol_max': df['solaire'].max(),
                'prod_moy': df['prod_totale'].mean(),
                'prod_max': df['prod_totale'].max(),
                'conso_moy': df['conso_abs'].mean(),
                'conso_max': df['conso_abs'].max(),
                'conso_min': df['conso_abs'].min(),
                'surplus_moy': df['surplus'].mean(),
                'surplus_max': df['surplus'].max(),
                'surplus_min': df['surplus'].min(),
                'heures_excedent': heures_excedent,
                'energie_excedent_twh': energie_excedent,
            },
            'pic': {
                'heure_id': idx_max,
                'jour': row_max['jour'],
                'heure': row_max['heure'],
                'nucleaire': row_max['nucleaire'],
                'eolien': row_max['eolien'],
                'solaire': row_max['solaire'],
                'hydraulique': row_max['hydraulique'],
                'autres': row_max['autres'],
                'prod_totale': row_max['prod_totale'],
                'conso': abs(row_max['consommation']),
                'surplus': row_max['surplus'],
            }
        }
    
    return donnees


def _render_resultat_dimensionnement(donnees):
    """Affiche le résultat principal et la méthodologie."""
    
    st.header("🎯 Capacité d'Électrolyseurs à Installer")
    
    # Séparer semaines excédentaires et déficitaires
    semaines_excedentaires = {k: v for k, v in donnees.items() if k != 'hiver_froid'}
    semaine_deficitaire = donnees.get('hiver_froid')
    
    # Calcul de la moyenne des pics (hors hiver froid)
    pics_excedentaires = [d['stats']['surplus_max'] for d in semaines_excedentaires.values()]
    moyenne_pics = np.mean(pics_excedentaires)
    capacite_cible = round(moyenne_pics)
    
    max_absolu = max(d['stats']['surplus_max'] for d in donnees.values())
    
    # Résultat principal
    col1, col2, col3 = st.columns([2, 2, 2])
    
    with col1:
        st.metric(
            "⚡ Capacité cible",
            f"{capacite_cible:.0f} GW",
            help="Moyenne des pics de surplus des semaines excédentaires"
        )
    
    with col2:
        st.metric(
            "📊 Moyenne des pics",
            f"{moyenne_pics:.1f} GW",
            f"sur {len(semaines_excedentaires)} semaines"
        )
    
    with col3:
        st.metric(
            "📈 Max absolu (non retenu)",
            f"{max_absolu:.1f} GW",
            "surdimensionnement",
            delta_color="off"
        )
    
    st.success(f"""
    ### ✅ Conclusion
    
    La capacité d'électrolyse cible est estimée à **{moyenne_pics:.1f} GW**, 
    soit **{capacite_cible:.0f} GW** après arrondi.
    
    Ce dimensionnement constitue un **compromis réaliste** permettant de valoriser 
    une part importante des excédents de production électrique tout en évitant 
    un surdimensionnement coûteux.
    """)
    
    # Méthodologie
    st.markdown("---")
    st.header("📐 Méthodologie de Dimensionnement")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("""
        #### ✅ Semaines EXCÉDENTAIRES (incluses)
        
        Ces semaines présentent des surplus significatifs et sont 
        représentatives des situations où l'électrolyse serait utilisée.
        """)
        
        for code, d in semaines_excedentaires.items():
            st.markdown(f"""
            - **{d['nom']}** : pic de **{d['stats']['surplus_max']:.1f} GW**
              - Heures en excédent : {d['stats']['heures_excedent']}/168 ({d['stats']['heures_excedent']/168*100:.0f}%)
            """)
    
    with col2:
        st.markdown("""
        #### ❌ Semaine DÉFICITAIRE (exclue)
        
        Cette semaine est exclue car elle correspond à une situation 
        de forte tension du système électrique.
        """)
        
        if semaine_deficitaire:
            d = semaine_deficitaire
            st.warning(f"""
            **{d['nom']}** : pic de seulement **{d['stats']['surplus_max']:.1f} GW**
            
            - FC nucléaire très élevé : {d['fc']:.0f}%
            - Heures en excédent : {d['stats']['heures_excedent']}/168 ({d['stats']['heures_excedent']/168*100:.0f}%)
            - Surplus moyen : {d['stats']['surplus_moy']:.1f} GW (déficitaire)
            
            → Semaine de forte demande (chauffage), le système est globalement déficitaire.
            """)
    
    # Histogramme
    st.markdown("---")
    st.header("📊 Comparaison des Pics de Surplus")
    
    fig = go.Figure()
    
    noms = []
    pics = []
    couleurs = []
    
    for code, d in donnees.items():
        noms.append(d['nom'])
        pics.append(d['stats']['surplus_max'])
        if code == 'hiver_froid':
            couleurs.append('#e74c3c')
        else:
            couleurs.append('#3498db')
    
    fig.add_trace(go.Bar(
        x=noms, y=pics,
        marker_color=couleurs,
        text=[f"{p:.1f} GW" for p in pics],
        textposition='outside'
    ))
    
    fig.add_hline(
        y=moyenne_pics, 
        line_dash="dash", line_color="green", line_width=3,
        annotation_text=f"Moyenne (hors hiver froid) : {moyenne_pics:.1f} GW",
        annotation_position="top right"
    )
    
    fig.update_layout(
        title="Pics de surplus par semaine type (Δmax)",
        yaxis_title="Surplus maximal (GW)",
        height=450, showlegend=False
    )
    
    if 'hiver_froid' in donnees:
        fig.add_annotation(
            x=donnees['hiver_froid']['nom'],
            y=donnees['hiver_froid']['stats']['surplus_max'] + 2,
            text="❌ Exclu",
            showarrow=False, font=dict(color='red', size=12)
        )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("""
    - 🔵 **Bleu** : Semaines excédentaires (incluses)
    - 🔴 **Rouge** : Semaine déficitaire (exclue)
    - 🟢 **Ligne verte** : Moyenne → **Capacité cible**
    """)
    
    # Tableau récapitulatif
    st.markdown("---")
    st.header("📋 Tableau Récapitulatif")
    
    rows = []
    for code, d in donnees.items():
        rows.append({
            'Semaine': d['nom'],
            'Statut': '❌ Exclu' if code == 'hiver_froid' else '✅ Inclus',
            'FC Nucléaire': f"{d['fc']:.1f}%",
            'Surplus Moyen': f"{d['stats']['surplus_moy']:.1f} GW",
            'Surplus Max (Δmax)': f"{d['stats']['surplus_max']:.1f} GW",
            'Heures excédent': f"{d['stats']['heures_excedent']}/168",
            '% temps excédent': f"{d['stats']['heures_excedent']/168*100:.0f}%",
        })
    
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    
    # Formule finale
    st.markdown("---")
    st.header("🧮 Calcul Final")
    
    formule_parts = [f"{d['stats']['surplus_max']:.1f}" for d in semaines_excedentaires.values()]
    formule = " + ".join(formule_parts)
    
    st.latex(f"""
    P_{{élec,cible}} = \\frac{{{formule}}}{{{len(semaines_excedentaires)}}} = {moyenne_pics:.1f} \\text{{ GW}} \\approx {capacite_cible:.0f} \\text{{ GW}}
    """)


def _render_analyse_surplus(donnees):
    """Affiche l'analyse Production vs Consommation avec courbe de surplus."""
    
    st.header("📈 Analyse Production vs Consommation")
    
    st.markdown("""
    Le **surplus horaire Δ(t)** est calculé comme la différence entre production et consommation :
    
    $$\\Delta(t) = P_{production}(t) - P_{consommation}(t)$$
    
    - **Δ(t) > 0** : Surplus → Électricité disponible pour électrolyse
    - **Δ(t) < 0** : Déficit → Besoin d'imports ou de stockage
    """)
    
    semaine_code = st.selectbox(
        "Sélectionner une semaine",
        list(donnees.keys()),
        format_func=lambda x: donnees[x]['nom'],
        key='analyse_semaine'
    )
    
    d = donnees[semaine_code]
    df = d['df']
    
    if semaine_code == 'hiver_froid':
        st.warning("⚠️ Cette semaine est **exclue** du calcul (déficitaire)")
    else:
        st.success("✅ Cette semaine est **incluse** dans le calcul")
    
    # Graphique double
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
        row_heights=[0.6, 0.4],
        subplot_titles=(
            f"Production vs Consommation - {d['nom']}",
            f"Surplus Δ(t) - Pic : {d['stats']['surplus_max']:.1f} GW"
        )
    )
    
    # Production empilée
    for filiere, col, color in [
        ('nucleaire', 'Nucléaire', 'rgba(231, 76, 60, 0.7)'),
        ('eolien', 'Éolien', 'rgba(26, 188, 156, 0.7)'),
        ('solaire', 'Solaire', 'rgba(241, 196, 15, 0.7)'),
        ('hydraulique', 'Hydraulique', 'rgba(52, 152, 219, 0.7)'),
        ('autres', 'Autres', 'rgba(155, 89, 182, 0.7)')
    ]:
        fig.add_trace(go.Scatter(
            x=df['heure_id'], y=df[filiere],
            name=col, stackgroup='prod',
            fillcolor=color, line=dict(width=0),
        ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=df['heure_id'], y=df['conso_abs'],
        name='Consommation', mode='lines',
        line=dict(color='#2c3e50', width=3, dash='dash'),
    ), row=1, col=1)
    
    # Surplus
    colors_surplus = ['#27ae60' if v > 0 else '#e74c3c' for v in df['surplus']]
    
    fig.add_trace(go.Bar(
        x=df['heure_id'], y=df['surplus'],
        name='Surplus Δ(t)', marker_color=colors_surplus, showlegend=False,
    ), row=2, col=1)
    
    fig.add_hline(y=d['stats']['surplus_max'], line_dash="dash", line_color="green",
                  row=2, col=1, annotation_text=f"Δmax = {d['stats']['surplus_max']:.1f} GW")
    fig.add_hline(y=0, line_color="black", line_width=2, row=2, col=1)
    
    fig.add_vline(x=d['pic']['heure_id'], line_dash="dot", line_color="green",
                  annotation_text=f"Pic: {d['pic']['jour']} {d['pic']['heure']}")
    
    tickvals = list(range(0, 168, 24))
    ticktext = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']
    
    fig.update_xaxes(tickmode='array', tickvals=tickvals, ticktext=ticktext, row=2, col=1)
    fig.update_yaxes(title_text="Puissance (GW)", row=1, col=1)
    fig.update_yaxes(title_text="Surplus Δ (GW)", row=2, col=1)
    
    for i in range(1, 7):
        fig.add_vline(x=i * 24, line_dash="dot", line_color="gray", opacity=0.3)
    
    fig.update_layout(
        height=700,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Surplus max (Δmax)", f"{d['stats']['surplus_max']:.1f} GW")
    col2.metric("Surplus moyen", f"{d['stats']['surplus_moy']:.1f} GW")
    col3.metric("Heures excédent", f"{d['stats']['heures_excedent']}/168")
    col4.metric("Énergie excédent", f"{d['stats']['energie_excedent_twh']:.2f} TWh")


def _render_detail_semaine(donnees):
    """Affiche le détail d'une semaine avec zoom sur le pic."""
    
    st.header("🔍 Détail par Semaine - Zoom sur le Pic")
    
    semaine_code = st.selectbox(
        "Sélectionner une semaine",
        list(donnees.keys()),
        format_func=lambda x: donnees[x]['nom'],
        key='detail_semaine'
    )
    
    d = donnees[semaine_code]
    df = d['df']
    pic = d['pic']
    
    st.markdown(f"### {d['nom']}")
    
    if semaine_code == 'hiver_froid':
        st.warning("⚠️ Semaine **exclue** du calcul")
    
    # Zoom sur le pic
    st.subheader(f"⚡ Heure de pic : {pic['jour']} à {pic['heure']}")
    
    fig_pic = go.Figure()
    
    for filiere, val, color in [
        ('Nucléaire', pic['nucleaire'], '#e74c3c'),
        ('Éolien', pic['eolien'], '#1abc9c'),
        ('Solaire', pic['solaire'], '#f1c40f'),
        ('Hydraulique', pic['hydraulique'], '#3498db'),
        ('Autres', pic['autres'], '#9b59b6')
    ]:
        fig_pic.add_trace(go.Bar(
            y=['Production'], x=[val],
            name=filiere, orientation='h',
            marker_color=color,
            text=f"{val:.1f}", textposition='inside'
        ))
    
    fig_pic.add_vline(
        x=pic['conso'], line_dash="dash", line_color="#2c3e50", line_width=3,
        annotation_text=f"Consommation: {pic['conso']:.1f} GW"
    )
    
    fig_pic.update_layout(
        barmode='stack',
        title=f"Décomposition de la production au pic ({pic['jour']} {pic['heure']})",
        xaxis_title="Puissance (GW)",
        height=200, showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.1)
    )
    
    st.plotly_chart(fig_pic, use_container_width=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
        #### 📊 Production au pic
        
        | Filière | Puissance |
        |---------|-----------|
        | 🔴 Nucléaire | **{pic['nucleaire']:.1f} GW** |
        | 🟢 Éolien | **{pic['eolien']:.1f} GW** |
        | 🟡 Solaire | **{pic['solaire']:.1f} GW** |
        | 🔵 Hydraulique | **{pic['hydraulique']:.1f} GW** |
        | 🟣 Autres | **{pic['autres']:.1f} GW** |
        | **TOTAL** | **{pic['prod_totale']:.1f} GW** |
        """)
    
    with col2:
        st.markdown(f"""
        #### ⚡ Bilan au pic
        
        | Paramètre | Valeur |
        |-----------|--------|
        | Production totale | **{pic['prod_totale']:.1f} GW** |
        | Consommation | **{pic['conso']:.1f} GW** |
        | **SURPLUS (Δmax)** | **{pic['surplus']:.1f} GW** |
        """)
        
        if pic['surplus'] > 0:
            st.success(f"→ **{pic['surplus']:.1f} GW** disponibles pour l'électrolyse")
        else:
            st.error(f"→ Déficit de **{abs(pic['surplus']):.1f} GW**")
    
    # Lecture physique
    st.markdown("---")
    st.subheader("🔬 Lecture physique du pic")
    
    if pic['eolien'] > pic['solaire']:
        source_principale = "éolienne"
        valeur_principale = pic['eolien']
    else:
        source_principale = "solaire"
        valeur_principale = pic['solaire']
    
    jour = pic['jour']
    if 'SAMEDI' in jour or 'DIMANCHE' in jour:
        contexte = "week-end (faible consommation industrielle)"
    else:
        contexte = "jour de semaine"
    
    st.info(f"""
    **Origine du pic de surplus :**
    
    - **Moment** : {jour} à {pic['heure']} ({contexte})
    - **Production ENR** : {pic['eolien'] + pic['solaire']:.1f} GW (éolien: {pic['eolien']:.1f} + solaire: {pic['solaire']:.1f})
    - **Production nucléaire** : {pic['nucleaire']:.1f} GW
    - **Consommation** : {pic['conso']:.1f} GW
    
    → Le surplus apparaît car la **production {source_principale} ({valeur_principale:.1f} GW)** 
    combinée au nucléaire dépasse la consommation.
    """)


def _render_simulation_fc(donnees):
    """Simule l'impact du FC nucléaire sur le dimensionnement."""
    
    st.header("⚡ Simulation : Impact du FC Nucléaire")
    
    fc_simule = st.slider(
        "FC Nucléaire à simuler",
        min_value=50.0, max_value=95.0, value=75.0, step=1.0,
        help="FC de référence RTE : 74.4%"
    )
    
    st.markdown("---")
    
    resultats = []
    
    for code, data in donnees.items():
        df_temp = data['df'].copy()
        fc_base = data['fc']
        
        nuc_cible = CAPACITE_NUCLEAIRE_2050 * (fc_simule / 100)
        nuc_moy_base = df_temp['nucleaire'].mean()
        
        if nuc_moy_base > 0:
            ratio = nuc_cible / nuc_moy_base
            df_temp['nuc_sim'] = (df_temp['nucleaire'] * ratio).clip(upper=CAPACITE_NUCLEAIRE_2050)
        else:
            df_temp['nuc_sim'] = df_temp['nucleaire']
        
        df_temp['prod_sim'] = df_temp['nuc_sim'] + df_temp['eolien'] + df_temp['solaire'] + df_temp['hydraulique'] + df_temp['autres']
        df_temp['surplus_sim'] = df_temp['prod_sim'] - df_temp['conso_abs']
        
        resultats.append({
            'code': code,
            'nom': data['nom'],
            'fc_base': fc_base,
            'surplus_max_base': data['stats']['surplus_max'],
            'surplus_max_sim': df_temp['surplus_sim'].max(),
            'exclu': code == 'hiver_froid'
        })
    
    inclus = [r for r in resultats if not r['exclu']]
    moyenne_base = np.mean([r['surplus_max_base'] for r in inclus])
    moyenne_sim = np.mean([r['surplus_max_sim'] for r in inclus])
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Capacité (RTE)", f"{moyenne_base:.1f} GW")
    col2.metric("Capacité (simulée)", f"{moyenne_sim:.1f} GW", f"{moyenne_sim - moyenne_base:+.1f} GW")
    col3.metric("FC simulé", f"{fc_simule:.0f}%")
    
    # Tableau
    rows = []
    for r in resultats:
        rows.append({
            'Semaine': r['nom'],
            'Statut': '❌ Exclu' if r['exclu'] else '✅ Inclus',
            'FC Scénario': f"{r['fc_base']:.0f}%",
            'Δmax (base)': f"{r['surplus_max_base']:.1f} GW",
            'Δmax (simulé)': f"{r['surplus_max_sim']:.1f} GW",
            'Delta': f"{r['surplus_max_sim'] - r['surplus_max_base']:+.1f} GW"
        })
    
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    
    # Graphique
    fig = go.Figure()
    
    noms = [r['nom'] for r in resultats]
    base = [r['surplus_max_base'] for r in resultats]
    sim = [r['surplus_max_sim'] for r in resultats]
    
    fig.add_trace(go.Bar(
        name='Scénario RTE', x=noms, y=base,
        marker_color=['#bdc3c7' if r['exclu'] else '#3498db' for r in resultats],
        text=[f"{v:.1f}" for v in base], textposition='outside'
    ))
    
    fig.add_trace(go.Bar(
        name=f'Simulé (FC={fc_simule:.0f}%)', x=noms, y=sim,
        marker_color=['#e74c3c' if r['exclu'] else '#27ae60' for r in resultats],
        text=[f"{v:.1f}" for v in sim], textposition='outside'
    ))
    
    fig.add_hline(y=moyenne_base, line_dash="dash", line_color="blue",
                  annotation_text=f"Moyenne RTE: {moyenne_base:.1f} GW")
    fig.add_hline(y=moyenne_sim, line_dash="dash", line_color="green",
                  annotation_text=f"Moyenne simulée: {moyenne_sim:.1f} GW")
    
    fig.update_layout(
        barmode='group',
        title="Impact du FC sur les pics de surplus",
        yaxis_title="Surplus max (GW)", height=450
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    delta = moyenne_sim - moyenne_base
    if delta > 0:
        st.warning(f"""
        Avec un FC de **{fc_simule:.0f}%**, la capacité augmente de **{delta:.1f} GW** 
        (de {moyenne_base:.1f} à {moyenne_sim:.1f} GW).
        """)
    elif delta < 0:
        st.info(f"""
        Avec un FC de **{fc_simule:.0f}%**, la capacité diminue de **{abs(delta):.1f} GW** 
        (de {moyenne_base:.1f} à {moyenne_sim:.1f} GW).
        """)
