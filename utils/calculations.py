"""
⚡ Mix Énergétique - Fonctions de Calcul
=======================================
Interpolation, facteur de charge, etc.
"""

import numpy as np
from scipy.interpolate import interp1d

from config import HEURES_PAR_AN


def interpoler(donnees, annees_cibles, mode='linear'):
    """
    Interpolation entre les points RTE.
    
    Args:
        donnees: dict {annee: valeur}
        annees_cibles: list des années à interpoler
        mode: 'linear' (interpolation linéaire) ou 'step' (fonction escalier)
    
    Returns:
        dict: {annee: valeur_interpolée}
    
    Notes:
        - mode='linear' : Pour ENR et autres filières (progression continue)
        - mode='step' : Pour nucléaire (réacteurs ajoutés d'un coup)
    """
    if not donnees:
        return {a: 0 for a in annees_cibles}
    
    annees_src = sorted(donnees.keys())
    valeurs_src = [donnees[a] for a in annees_src]
    
    if mode == 'step':
        # Fonction escalier : prend la valeur du point précédent
        result = {}
        for annee in annees_cibles:
            val = valeurs_src[0]  # Valeur par défaut
            for i, a_src in enumerate(annees_src):
                if a_src <= annee:
                    val = valeurs_src[i]
                else:
                    break
            result[annee] = max(val, 0)
        return result
    else:
        # Interpolation linéaire
        f = interp1d(annees_src, valeurs_src, kind='linear', fill_value='extrapolate')
        return dict(zip(annees_cibles, np.maximum(f(annees_cibles), 0)))


def interpoler_filiere(donnees, annees_cibles, filiere):
    """
    Interpolation avec le bon mode selon la filière.
    
    Args:
        donnees: dict {annee: valeur}
        annees_cibles: list des années
        filiere: nom de la filière
    
    Returns:
        dict: {annee: valeur_interpolée}
    
    Notes:
        - Nucléaire : mode 'step' (escalier)
        - Autres : mode 'linear' (continu)
    """
    if filiere == 'Nucléaire':
        return interpoler(donnees, annees_cibles, mode='step')
    else:
        return interpoler(donnees, annees_cibles, mode='linear')


def calculer_fc(prod_twh, capa_gw):
    """
    Calcule le facteur de charge.
    
    Args:
        prod_twh: Production en TWh
        capa_gw: Capacité en GW
    
    Returns:
        float: Facteur de charge en % (0-100)
    
    Formula:
        FC = Production / (Capacité × 8760h / 1000) × 100
    """
    if capa_gw > 0:
        energie_max = capa_gw * HEURES_PAR_AN / 1000  # TWh
        return min(max(prod_twh / energie_max * 100, 0), 100)
    return 0


def get_col_safe(df, col_name, default=0):
    """
    Récupère une colonne de manière sécurisée.
    
    Args:
        df: DataFrame
        col_name: Nom de la colonne
        default: Valeur par défaut si colonne absente
    
    Returns:
        Series: Colonne ou série de valeurs par défaut
    """
    import pandas as pd
    if col_name in df.columns:
        return abs(pd.to_numeric(df[col_name], errors='coerce').fillna(default))
    return pd.Series([default] * len(df))
