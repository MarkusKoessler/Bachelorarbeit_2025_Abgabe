# Modellierung und Simulation des Netzanschlusses zum Strom-/Energienetz
"""
Dient der Preisbestimmung für Bezug und Einspeisung gemäß Tarif

ACHTUNG UMRECHNUNG NÖTIG: 
Spotmarktpreis ist €/MWh. 
Die Umrechnung in ct/kWh ist wie folgt: Preis in MWh / 10 = ct/kWh
z. B. 85,29 €/MWh --> Preis durch 10 dividiert --> 85,29 : 10 = 8,529. 
Der Spotmarktpreis beträgt für diese Stunde also 8,529 ct/kWh.
"""

import pandas as pd
from datetime import datetime

class Netzanschluss:
    def __init__(self, csv_datei: str, einspeiseverguetung_ct_pro_kwh: float = 7.87):
        """
        Initialisiert den Netzanschluss mit Strompreisdaten und Einspeisevergütung.
        bei Teileinspeisung bis 10 kWp gilt:
        Ab 1. August 2025 sinken die Tarife um 1%, z.B. von 7,94 auf etwa 7,87 Ct/kWh

        :param csv_datei: Pfad zur CSV-Datei mit Zeitstempel und Preis.
        :param einspeiseverguetung_ct_pro_kwh: Fester Einspeisepreis in cent/kWh.
        """
        self.einspeiseverguetung = einspeiseverguetung_ct_pro_kwh
        self.menge_eingespeist = 0.0
        self.menge_bezogen = 0.0
        self.menge_ueberschuss_nicht_verwertbar = 0.0 # wenn zu Einspeisung bei 0.0 ct gezwungen
        self.jahreszahl = None

        # Jahreszahl aus dem Dateinamen extrahieren:
        datei = str(csv_datei.name) 
        for i in range(len(datei) - 3):  # -3, da 4-stellige Zahl
            teil = datei[i:i+4]
            if teil.isdigit():  # Prüfen, ob alle 4 Zeichen Ziffern sind
                jahr = int(teil)
                if 2000 <= jahr <= 2025:
                    self.jahreszahl = jahr


        # Dataframe für ausgewählte PV-Werte als Instanzvariable aus CSV-Datei generieren
        self.df = pd.read_csv(csv_datei)
        
        # WICHTIG: Einlesen eines Datums-Strings aus CSV-Datei konvertiert nicht automatisch zu DateTime-Format
        # Prüfen, ob die erste Spalte im datetime-Format ist
        # weitere Kontrolle bei Instanziierung mittels csv_import.pruefe_datetime_spalte()
        while(True):
            if not pd.api.types.is_datetime64_any_dtype(self.df[self.df.columns[0]]):
                print("Netzanschluss: Erste Spalte enthält keine DateTime-Objekte. Wird konvertiert...")
                self.df[self.df.columns[0]] = pd.to_datetime(self.df[self.df.columns[0]], errors='coerce')
            else:
                print("Netzanschluss: Erste Spalte enthält DateTime-Objekte. Sollte passen")
                break

        # Entferne alle Zeilen, deren Datum der 29. Februar ist
        self.df['monat'] = self.df.iloc[:, 0].dt.month
        self.df['tag'] = self.df.iloc[:, 0].dt.day
        mask_kein_29_feb = ~((self.df['monat'] == 2) & (self.df['tag'] == 29))
        self.df = self.df[mask_kein_29_feb].reset_index(drop=True)

        # Ertragsliste nur aus Spalte mit Erträgen erstellen
        self.strompreis_liste = self.df.iloc[:, 1].tolist()

        # Entferne temporäre Hilfsspalten
        self.df.drop(columns=['monat', 'tag'], inplace=True)

    
    def get_jahresliste_strompreise(self):
        return self.strompreis_liste


# Jahreszahl für Kennzahlen und Parameter der Simulation
    def get_jahreszahl_strompreis(self):
        return self.jahreszahl


    def get_strompreis_zum_zeitpunkt(self, i: int) -> float:
        """
        Gibt den Strompreis zum angegebenen Zeitpunkt zurück
        """
        if 0 <= i < len(self.strompreis_liste):
            return self.strompreis_liste[i]


    def get_einspeiseverguetung(self, i: int) -> float:
        """
        Gibt die Einspeisevergütung zum angegebenen Zeitpunkt zurück.
        Wichtig ist hier insbesondere, ob aufgrund des aktuellen Strompreises
        eine Einspeisung überhaupt möglich ist bzw. ob die Einspeisevergütung = 0 ist
        -> Trägt dem "Solarspitzengesetz" Rechnung (seit 25.02.2025 in Kraft --> BGBl-Veröffentlichung: 24.02.2025)
        """
        if self.get_strompreis_zum_zeitpunkt(i) < 0:
            return 0.0
        else:
            return self.einspeiseverguetung


    def get_menge_zuletzt_eingespeist(self):
        """
        Gibt die Menge Energie in kWh zurück, die im aktuellen Zeitschritt ins 
        Netz eingespeist wurde.
        """
        rueckgabewert = self.menge_eingespeist
        self.menge_eingespeist = 0.0
        return rueckgabewert


    def get_menge_zuletzt_nicht_einspeisbar(self):
        """
        Gibt die Menge Energie in kWh zurück, die im aktuellen Zeitschritt nicht 
        ins Netz eingespeist werden konnte, da der Strompreis < 0 war und keine
        Abnahme durch den Netzbetreiber erfolgte.
        """
        rueckgabewert = self.menge_ueberschuss_nicht_verwertbar
        self.menge_ueberschuss_nicht_verwertbar = 0.0
        return rueckgabewert


    def get_menge_zuletzt_bezogen(self):
        """
        Gibt die Menge Energie in kWh zurück, die im aktuellen Zeitschritt aus 
        dem Netz bezogen wurde.
        """
        rueckgabewert = self.menge_bezogen
        self.menge_bezogen = 0.0
        return rueckgabewert
    

    def speise_ins_netz(self, strommenge_in_kwH: float, einspeiseverguetung_aktuell: float) -> float:
        """
        Modelliert die Menge an Strom in kWh, die in das Netz eingespeist wird:
        Verrechnung erfolgt extern über Einspeisevergütung.\n
        strommenge_in_kwH * self.get_einspeiseverguetung()\n
        ACHTUNG: Einspeisung ist nur unter best. Bedingungen möglich (Marktsituation).
        --> wird berücksichtigt durch Einspeisevergütung (= 0 ct, wenn nicht möglich)

        :Returns:
        :self.menge_eingespeist: eingespeiste Strommenge in kWh für Verrechnung im Caller
        :self.menge_ueberschuss_nicht_verwertbar: nicht einspeisbare Strommenge in kWh für Verrechnung im Caller
        """

        if einspeiseverguetung_aktuell > 0:
            self.menge_eingespeist = strommenge_in_kwH
            print(f"{self.menge_eingespeist} kWh wurden in das Stromnetz eingespeist. Vergütung dafür: {self.menge_eingespeist * einspeiseverguetung_aktuell} ct")
            # return self.menge_eingespeist
        else:
            self.menge_ueberschuss_nicht_verwertbar = strommenge_in_kwH
            print(f"{self.menge_ueberschuss_nicht_verwertbar} kWh durften nicht in das Stromnetz eingespeist werden, weil Strompreis < 0.")
            # return self.menge_ueberschuss_nicht_verwertbar
        

    def beziehe_aus_netz(self, strommenge_in_kwH: float) -> float:
        """
        Modelliert die Menge an Strom in kWh, die aus dem Netz bezogen wird.
        Verrechnung erfolgt extern mit dynamischem Strompreis bzw. Strommarktpreis.
        ACHTUNG: Bezug aus dem Netz ist i. d. R. immer möglich.

        :Returns:
        :self.menge_bezogen: bezogene Strommenge in kWh für Verrechnung im Caller
        """
        self.menge_bezogen = strommenge_in_kwH
        print(f"{self.menge_bezogen} kWh wurden aus dem Stromnetz bezogen.")
        # return self.menge_bezogen
