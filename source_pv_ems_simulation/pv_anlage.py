# Modellierung und Simulation der PV-Anlage
"""
nutzt PV-Daten aus CSV-Dateien um Ertrag der PV-Anlage pro Zeiteinheit zu simulieren
Erträge sind negativ ggü. Verbrauch (positiv) ==> Bilanz < 0, wenn mehr erzeugt als verbraucht!
"""
from pathlib import Path
import math
import pandas as pd
from datetime import datetime

KWPEAK_PV_ANLAGEN = (0, 10, 11, 9) #kWp der PV-Anlagen 1, 2, 3
# [0] = 0, damit Tupel-Index gleich Auswahl PV-Anlage {1, 2, 3} aus CSV-Datei

class PVAnlage:
    """
    :param: 
        peak_leistung: je nach ausgewählter PV-Anlage
    
    
    def get_ertrag_aktueller_zeitschritt(:datetime) -> pd.DataFrame:
        für Messeinrichtung, Bilanzierung
        auch Rückgabe von "Gesamt- und Durchschnittswerten"
    def get_ertrag_fuer_tag(tag:int, monat: int) -> pd.DataFrame:
        insb. für plots
        auch Rückgabe von "Gesamt- und Durchschnittswerten"
    def get_ertrag_fuer_monat(monat:int) -> pd.DataFrame:
        insb. für plots
        auch Rückgabe von "Gesamt- und Durchschnittswerten"
    """

    def __init__(self, csv_datei, spalte_index: int):
        self.peak_leistung = int(KWPEAK_PV_ANLAGEN[spalte_index])
        self.df = pd.read_csv(csv_datei, usecols=[0, spalte_index])

        # WICHTIG: Einlesen eines Datums-Strings aus CSV-Datei konvertiert nicht automatisch zu DateTime-Format
        # Prüfen, ob die erste Spalte im datetime-Format ist
        # weitere Kontrolle bei Instanziierung mittels csv_import.pruefe_datetime_spalte()
        while(True):
            if not pd.api.types.is_datetime64_any_dtype(self.df[self.df.columns[0]]):
                print("PV-Anlage: Erste Spalte enthält keine DateTime-Objekte. Wird konvertiert...")
                self.df[self.df.columns[0]] = pd.to_datetime(self.df[self.df.columns[0]], errors='coerce')
            else:
                print("PV-Anlage: Erste Spalte enthält DateTime-Objekte. Sollte passen")
                break

        # Entferne alle Zeilen, deren Datum der 29. Februar ist
        self.df['monat'] = self.df.iloc[:, 0].dt.month
        self.df['tag'] = self.df.iloc[:, 0].dt.day
        mask_kein_29_feb = ~((self.df['monat'] == 2) & (self.df['tag'] == 29))
        self.df = self.df[mask_kein_29_feb].reset_index(drop=True)

        # Ertragsliste nur aus Spalte mit Erträgen erstellen
        self.ertrags_liste = self.df.iloc[:, 1].tolist()

        # Entferne temporäre Hilfsspalten
        self.df.drop(columns=['monat', 'tag'], inplace=True)

        self.kumulierter_ertrag_zeitraum = 0
        self.kumulierter_ertrag_jahr = 0

    def get_ertrag_pro_zeitschritt(self, i: int) -> float:
        """
        Gibt den Ertrag für den Zeitschritt i zurück.
        """
        if 0 <= i < len(self.ertrags_liste):
            return self.ertrags_liste[i]
        else:
            raise IndexError(f"Zeitschritt {i} liegt außerhalb des gültigen Bereichs (0–{len(self.ertrags_liste)-1}).")


    def get_kwpeak(self) -> int:
        """
        Rückgabe der kWp der Anlage als int
        """
        return self.peak_leistung

