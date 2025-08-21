"""
Alles, was mit der Zeitserie und den Zeitschritten als Grundlage der Simulation 
zu tun hat.
"""

import pandas as pd
from datetime import datetime # u. a. für Zeitstempelerstellung zum Speichern

import csv_import as csvi

def erstelle_zeitserie(start_jahr=2025, intervall='1min'):
# Auflösung je nach Parameter 'intervall': intervall='15s', '1min', '30s'
    start = pd.Timestamp(f'{start_jahr}-01-01 00:00:00')
    ende = pd.Timestamp(f'{start_jahr}-12-31 23:59:00')
    # letzte Minute des Jahres vernachlässigen --> Simulation zu Ende
    # auch wenn die Jahreszahl für die Simulation nicht benötigt, ist das Jahr
    # trotzedem relevant wegen der Anzahl der Tage (2016 ist z. B. ein Schaltjahr)

    # Erzeuge die Zeitreihe mit dem gewünschten Intervall
    zeitserie = pd.date_range(start=start, end=ende, freq=intervall)[1:] 
    # den ersten Wert des Jahres (z. B. 2016-01-01 00:00:00) ausnehmen, damit Start des Jahres bei 
    # 00:01:00 beginnt --> sämtliche Betrachtungen in der Simulation beziehen sich auf die 
    # "vergangene" Minute bzw. den "vergangenen" Zeitschritt

    # Rückgabe als DataFrame mit einer einzigen Spalte
    df_zeit = pd.DataFrame({
        'zeit': zeitserie, # datetime64
    })
    return df_zeit['zeit'].tolist()

