"""
⚡ Mix Énergétique - Chargement des Données (CORRIGÉ)
=====================================================
Fonctions pour charger les différentes sources de données.

CORRECTION: Recherche des fichiers Excel nucléaire dans data/historique/
"""

import streamlit as st
import pandas as pd
import numpy as np
import glob
import os
import re

from config import (
    NOMS_SCENARIOS, CHEMIN_HISTORIQUE, CHEMIN_SCENARIOS, 
    CHEMIN_SEMAINES_TYPES, FICHIER_ECO2MIX, FICHIER_SECTORIEL
)


# =============================================================================
# DONNÉES HISTORIQUES ECO2MIX
# =============================================================================

@st.cache_data
def charger_donnees_historiques():
    """
    Charge les données eco2mix (2015-2024).
    
    Returns:
        tuple: (prod_TWh, conso_TWh, monthly, df_raw) ou (None, None, None, None)
    """
    try:
        # Essayer plusieurs chemins possibles
        chemins = [
            FICHIER_ECO2MIX,
            'eco2mix-national-cons-def.csv',
            f'{CHEMIN_HISTORIQUE}eco2mix-national-cons-def.csv',
            'data/historique/eco2mix-national-cons-def.csv'
        ]
        
        df = None
        for chemin in chemins:
            if os.path.exists(chemin):
                df = pd.read_csv(chemin, sep=';', decimal=',', low_memory=False)
                break
        
        if df is None:
            return None, None, None, None
        
        df['datetime'] = pd.to_datetime(df['Date et Heure'], errors='coerce')
        df = df.dropna(subset=['datetime'])
        df['annee'] = df['datetime'].dt.year
        df['mois'] = df['datetime'].dt.month
        df = df[(df['annee'] >= 2015) & (df['annee'] <= 2024)]
        
        # Renommer les colonnes
        rename_dict = {
            'Nucléaire (MW)': 'Nucléaire',
            'Hydraulique (MW)': 'Hydraulique',
            'Eolien (MW)': 'Éolien',
            'Solaire (MW)': 'Solaire',
            'Gaz (MW)': 'Gaz',
            'Charbon (MW)': 'Charbon',
            'Fioul (MW)': 'Fioul',
            'Bioénergies (MW)': 'Bioénergies',
            'Consommation (MW)': 'Consommation'
        }
        df.rename(columns={k: v for k, v in rename_dict.items() if k in df.columns}, inplace=True)
        
        filieres = ['Nucléaire', 'Hydraulique', 'Éolien', 'Solaire', 'Gaz', 'Charbon', 'Fioul', 'Bioénergies']
        
        # Convertir en MWh (données demi-horaires)
        for f in filieres + ['Consommation']:
            if f in df.columns:
                df[f] = pd.to_numeric(df[f], errors='coerce')
                df[f + '_MWh'] = df[f] * 0.5
        
        # Production annuelle en TWh
        cols_MWh = [f + '_MWh' for f in filieres if f + '_MWh' in df.columns]
        prod_TWh = df.groupby('annee')[cols_MWh].sum() / 1e6
        prod_TWh.columns = [c.replace('_MWh', '') for c in prod_TWh.columns]
        
        # Calculs dérivés
        if all(f in prod_TWh.columns for f in ['Gaz', 'Charbon', 'Fioul']):
            prod_TWh['Thermique'] = prod_TWh['Gaz'] + prod_TWh['Charbon'] + prod_TWh['Fioul']
        
        prod_TWh['Renouvelables'] = prod_TWh[['Hydraulique', 'Éolien', 'Solaire', 'Bioénergies']].sum(axis=1)
        prod_TWh['Total'] = prod_TWh[['Nucléaire', 'Hydraulique', 'Éolien', 'Solaire', 'Bioénergies', 'Thermique']].sum(axis=1)
        
        # Consommation annuelle
        conso_TWh = df.groupby('annee')['Consommation_MWh'].sum() / 1e6
        
        # Données mensuelles
        monthly = df.groupby(['annee', 'mois'])[[f + '_MWh' for f in filieres if f + '_MWh' in df.columns]].sum() / 1e6
        monthly.columns = [c.replace('_MWh', '') for c in monthly.columns]
        
        return prod_TWh, conso_TWh, monthly, df
        
    except FileNotFoundError:
        return None, None, None, None
    except Exception as e:
        st.error(f"Erreur chargement eco2mix: {e}")
        return None, None, None, None


# =============================================================================
# DONNÉES NUCLÉAIRE DÉTAILLÉES (EXCEL) - CORRIGÉ
# =============================================================================

@st.cache_data
def charger_donnees_nucleaire_excel():
    """
    Charge les données de production nucléaire par groupe depuis les fichiers Excel.
    
    Fichiers attendus:
        - *ProductionGroupe*.xls(x) dans data/historique/
        - *Centrales*reference*.xls(x) dans data/historique/
    
    Returns:
        tuple: (fc_annuel, df_detail, ref_nuke) ou (None, None, None)
    """
    try:
        # =====================================================================
        # CORRECTION: Chercher les fichiers dans PLUSIEURS DOSSIERS
        # =====================================================================
        dossiers = [
            '.',                      # Racine
            'data/historique',        # Structure standard
            'data/historique/',
            CHEMIN_HISTORIQUE,        # Depuis config.py
            'historique',             # Alternative
        ]
        
        fichiers_prod = []
        fichier_ref = None
        
        for dossier in dossiers:
            if not os.path.exists(dossier):
                continue
            
            # Fichiers de production par groupe
            patterns_prod = [
                f'{dossier}/*ProductionGroupe*.xls',
                f'{dossier}/*ProductionGroupe*.xlsx',
                f'{dossier}/ProductionGroupe*.xls',
                f'{dossier}/ProductionGroupe*.xlsx',
            ]
            for pattern in patterns_prod:
                fichiers_prod.extend(glob.glob(pattern))
            
            # Fichier de référence (puissances installées)
            if fichier_ref is None:
                patterns_ref = [
                    f'{dossier}/*reference*.xls',
                    f'{dossier}/*reference*.xlsx',
                    f'{dossier}/Centrales*.xls',
                    f'{dossier}/Centrales*.xlsx',
                ]
                for pattern in patterns_ref:
                    for f in glob.glob(pattern):
                        if 'Centrale' in f or 'production' in f.lower() or 'reference' in f.lower():
                            fichier_ref = f
                            break
                    if fichier_ref:
                        break
        
        # Supprimer les doublons
        fichiers_prod = list(set(fichiers_prod))
        
        if not fichiers_prod or not fichier_ref:
            return None, None, None
        
        # Charger le fichier de référence (puissances installées)
        ref = pd.read_csv(fichier_ref, sep="\t", engine="python", encoding="latin-1")
        ref = ref.rename(columns={
            "Nom de la centrale de production": "Groupe",
            "Capacité de production Installée (MW)": "Puissance_MW",
            "Type": "Filière"
        })
        ref["Groupe"] = ref["Groupe"].str.strip()
        ref["Puissance_MW"] = pd.to_numeric(ref["Puissance_MW"], errors="coerce")
        ref_nuke = ref[ref["Filière"].str.contains("Nuclé", case=False, na=False)]
        
        # Charger tous les fichiers de production
        df_all = pd.DataFrame()
        for f in sorted(fichiers_prod):
            raw = pd.read_csv(f, sep="\t", engine="python", encoding="latin-1", header=None, on_bad_lines="skip")
            header_groups = list(raw.iloc[1, :])
            
            temp = pd.read_csv(f, sep="\t", engine="python", encoding="latin-1",
                              skiprows=2, names=header_groups, on_bad_lines="skip")
            
            date_col = temp.columns[0]
            temp[date_col] = temp[date_col].astype(str).str.split(' ').str[0].str.split('+').str[0]
            temp['datetime'] = pd.to_datetime(temp[date_col], errors='coerce')
            temp = temp.dropna(subset=['datetime'])
            temp['annee'] = temp['datetime'].dt.year
            temp.drop(columns=[date_col], inplace=True)
            
            df_all = pd.concat([df_all, temp], ignore_index=True)
        
        # Extraire le mapping filière/groupe
        mapping_list = []
        for f in fichiers_prod:
            sample = pd.read_csv(f, sep="\t", engine="python", encoding="latin-1", nrows=2, header=None)
            filieres = list(sample.iloc[0, 1:])
            groupes = list(sample.iloc[1, 1:])
            mapping_list.append(pd.DataFrame({"Groupe": groupes, "Filière": filieres}))
        
        mapping = pd.concat(mapping_list).dropna().drop_duplicates()
        mapping["Groupe"] = mapping["Groupe"].str.strip()
        mapping["Filière"] = mapping["Filière"].str.strip()
        mapping_nuclear = mapping[mapping["Filière"].str.contains("Nuclé", case=False, na=False)]
        
        # Filtrer pour le nucléaire
        groupes_nuke = mapping_nuclear["Groupe"].dropna().unique().tolist()
        groupes_present = [g for g in groupes_nuke if g in df_all.columns]
        
        df_nuke = df_all[["datetime", "annee"] + groupes_present].copy()
        
        # Format long
        df_long = df_nuke.melt(
            id_vars=["datetime", "annee"],
            var_name="Groupe",
            value_name="prod_MWh"
        ).dropna(subset=["prod_MWh"])
        
        df_long = df_long.merge(ref_nuke[["Groupe", "Puissance_MW"]], on="Groupe", how="left")
        df_long["prod_MWh"] = pd.to_numeric(df_long["prod_MWh"], errors="coerce")
        df_long["Puissance_MW"] = pd.to_numeric(df_long["Puissance_MW"], errors="coerce")
        df_long = df_long.dropna(subset=["prod_MWh", "Puissance_MW"])
        df_long = df_long[df_long["Puissance_MW"] > 0]
        
        # Calcul du facteur de charge
        df_long["fc"] = df_long["prod_MWh"] / df_long["Puissance_MW"]
        df_long = df_long[df_long["fc"] >= 0]
        
        # Exclure Fessenheim
        df_long_sans_fess = df_long[~df_long['Groupe'].str.contains('FESSENHEIM', case=False, na=False)]
        
        # Agrégation annuelle
        fc_annuel = df_long_sans_fess.groupby('annee').agg(
            fc_mean=('fc', 'mean'),
            fc_std=('fc', 'std'),
            prod_total=('prod_MWh', 'sum')
        ).reset_index()
        
        # Capacité totale par année
        capa_annuel = df_long_sans_fess.groupby('annee')['Puissance_MW'].apply(
            lambda x: x.drop_duplicates().sum() / 1000  # MW → GW
        ).reset_index()
        capa_annuel.columns = ['annee', 'capacite_GW']
        
        fc_annuel = fc_annuel.merge(capa_annuel, on='annee')
        fc_annuel['prod_TWh'] = fc_annuel['prod_total'] / 1e6
        
        return fc_annuel, df_long_sans_fess, ref_nuke
        
    except Exception as e:
        st.warning(f"Fichiers Excel nucléaire non trouvés ou erreur: {e}")
        return None, None, None


# =============================================================================
# SCÉNARIOS RTE 2050
# =============================================================================

def detecter_scenarios():
    """
    Détecte les scénarios RTE disponibles dans le dossier.
    
    Returns:
        dict: {code: {nom, fichier_production, fichier_capacite}}
    """
    scenarios = {}
    
    # Chercher dans plusieurs chemins
    patterns = [
        f'{CHEMIN_SCENARIOS}rte2050-production_denergie_*.xlsx',
        f'{CHEMIN_SCENARIOS}rte2050-production_*.xlsx',
        'data/scenarios/rte2050-production_denergie_*.xlsx',
        'data/scenarios/rte2050-production_*.xlsx',
        'rte2050-production_denergie_*.xlsx',
        'rte2050-production_*.xlsx'
    ]
    
    fichiers_prod = []
    for pattern in patterns:
        fichiers_prod.extend(glob.glob(pattern))
    
    for f_prod in fichiers_prod:
        match = re.search(r'[_-]([MN]\d{1,2}|N03|NO3)\.xlsx$', f_prod, re.IGNORECASE)
        if match:
            code = match.group(1).upper()
            if code == 'NO3':
                code = 'N03'
            
            # Trouver le fichier capacité correspondant
            f_capa = f_prod.replace('production_denergie', 'capacite_de_production')
            if not os.path.exists(f_capa):
                f_capa = f_prod.replace('production', 'capacite')
            
            if os.path.exists(f_capa):
                scenarios[code] = {
                    'nom': NOMS_SCENARIOS.get(code, f'Scénario {code}'),
                    'fichier_production': f_prod,
                    'fichier_capacite': f_capa
                }
    
    return scenarios


@st.cache_data
def charger_scenario_rte(fichier_production, fichier_capacite):
    """
    Charge un scénario RTE (production et capacité).
    
    Args:
        fichier_production: Chemin du fichier de production
        fichier_capacite: Chemin du fichier de capacité
    
    Returns:
        tuple: (production_twh, capacite_gw, annees) ou (None, None, None)
    """
    try:
        df_prod = pd.read_excel(fichier_production, sheet_name='datas', header=None)
        
        # Extraire les années
        annee_cols, annees_rte = [], []
        for j, val in enumerate(df_prod.iloc[0, :].tolist()):
            if pd.notna(val) and isinstance(val, (int, float, np.integer, np.floating)):
                v = int(val)
                if 2000 <= v <= 2100:
                    annees_rte.append(v)
                    annee_cols.append(j)
        
        filieres_rte = ['Nucléaire', 'Éolien terrestre', 'Éolien en mer', 'Photovoltaïque',
                        'Énergies marines', 'Hydraulique', 'Bioénergies', 'Thermique']
        
        # Production
        production_twh = {}
        for i, filiere in enumerate(filieres_rte):
            row = 9 + i
            if row < len(df_prod):
                values = [float(df_prod.iloc[row, col]) if pd.notna(df_prod.iloc[row, col]) else 0.0 
                          for col in annee_cols]
                production_twh[filiere] = dict(zip(annees_rte, values))
        
        # Capacité
        df_capa = pd.read_excel(fichier_capacite, sheet_name='datas', header=None)
        header_capa = df_capa.iloc[0, :].tolist()
        
        annee_cols_capa = []
        for annee in annees_rte:
            for j, val in enumerate(header_capa):
                if pd.notna(val) and isinstance(val, (int, float, np.integer, np.floating)) and int(val) == annee:
                    annee_cols_capa.append(j)
                    break
        
        capacite_gw = {}
        for i, filiere in enumerate(filieres_rte):
            row = 1 + i
            if row < len(df_capa):
                values = [float(df_capa.iloc[row, col]) if pd.notna(df_capa.iloc[row, col]) else 0.0 
                          for col in annee_cols_capa]
                capacite_gw[filiere] = dict(zip(annees_rte, values))
        
        return production_twh, capacite_gw, annees_rte
    
    except Exception as e:
        st.error(f"Erreur scénario: {e}")
        return None, None, None


@st.cache_data
def charger_consommation_sectorielle():
    """
    Charge la consommation par secteur RTE.
    
    Returns:
        tuple: (conso_dict, annees) ou (None, None)
    """
    try:
        # Essayer plusieurs chemins
        chemins = [
            FICHIER_SECTORIEL,
            'rte2050-sectoriel.xlsx',
            f'{CHEMIN_SCENARIOS}rte2050-sectoriel.xlsx',
            'data/scenarios/rte2050-sectoriel.xlsx'
        ]
        
        df = None
        for chemin in chemins:
            if os.path.exists(chemin):
                df = pd.read_excel(chemin, sheet_name='datas', header=None)
                break
        
        if df is None:
            return None, None
        
        # Extraire les années
        annees, annee_cols = [], []
        for j in range(df.shape[1]):
            val = df.iloc[0, j]
            if pd.notna(val):
                try:
                    v = int(float(val))
                    if 2000 <= v <= 2100:
                        annees.append(v)
                        annee_cols.append(j)
                except:
                    continue
        
        secteurs = ['Résidentiel', 'Transports', 'Industrie', 'Tertiaire', 
                    'Agriculture', 'Électrolyse', 'Branche énergie']
        
        conso = {}
        for i, secteur in enumerate(secteurs):
            row = 1 + i
            if row < len(df):
                values = [float(df.iloc[row, col]) if pd.notna(df.iloc[row, col]) else 0.0 
                          for col in annee_cols]
                conso[secteur] = dict(zip(annees, values))
        
        # Total SANS électrolyse
        total_sans_h2 = {}
        for annee in annees:
            total_sans_h2[annee] = sum(conso[s].get(annee, 0) for s in secteurs if s != 'Électrolyse')
        conso['Total_sans_H2'] = total_sans_h2
        
        # Total avec électrolyse
        total_avec_h2 = {}
        for annee in annees:
            total_avec_h2[annee] = sum(conso[s].get(annee, 0) for s in secteurs)
        conso['Total'] = total_avec_h2
        
        return conso, annees
    except:
        return None, None


# =============================================================================
# SEMAINES TYPES
# =============================================================================

@st.cache_data
def charger_semaine_type(fichier):
    """
    Charge une semaine type RTE N03.
    
    Args:
        fichier: Chemin du fichier Excel
    
    Returns:
        DataFrame ou None
    """
    try:
        # Essayer le chemin direct et le chemin alternatif
        if not os.path.exists(fichier):
            # Essayer sans le préfixe data/semaines_types/
            fichier_alt = os.path.basename(fichier)
            if os.path.exists(fichier_alt):
                fichier = fichier_alt
            else:
                return None
        
        df = pd.read_excel(fichier, sheet_name=0)
        df = df.dropna(subset=['jour', 'heure'])
        
        # Colonnes numériques
        cols_numeriques = [
            'nucleaire', 'eolien', 'solaire', 'hydraulique',
            'autresproductionsfatalesdechetsbiomassebiogazhydroliennes',
            'biomethane', 'imports', 'consommation', 'exports',
            'injectionpower-to-gas-to-power', 'injectionvehicule-to-grid',
            'injectionbatteriesstationnaires', 'pompage',
            'soutiragepower-to-gas-to-power', 'soutiragevehicule-to-grid',
            'soutiragebatteriesstationnaires', 'effacements', 'defaillance'
        ]
        
        for col in cols_numeriques:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            else:
                df[col] = 0.0
        
        # Index horaire
        df = df.reset_index(drop=True)
        df['heure_id'] = df.index
        
        # Labels lisibles
        jours_ordre = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI', 'DIMANCHE']
        jours_court = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']
        df['jour_court'] = df['jour'].map(dict(zip(jours_ordre, jours_court)))
        df['label'] = df['jour_court'] + ' ' + df['heure'].astype(str)
        
        return df
    except Exception as e:
        st.error(f"Erreur chargement semaine type: {e}")
        return None