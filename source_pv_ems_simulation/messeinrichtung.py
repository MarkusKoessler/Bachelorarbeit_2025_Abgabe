"""
Die Messeinrichtung macht NICHTS aktiv:
Hier werden nur die Zustandswerte der einzelnen Objekte gesammelt und 
- in einen Zustandsvektor als Grundlage für das EMS zusammengefasst,
- pro Zeitschritt die Kennzahlen aufsummiert für die Endauswertung

--> das sind im Wesentlichen die Funktionalitäten eines SmartMeters, 
aber nicht vollumfänglich

Der Zustandsvektor liefert die Elemente für die Observations im EMS (siehe ems.py) 
"""

import csv
import pandas as pd
from pathlib import Path
from datetime import datetime

import konstanten

class Messeinrichtung:
    """
    Die Klasse Messeinrichtung:
    - sammelt alle Zustands- und Statuswerte aller beteiligten Klassen
    in eine Zustandsvektor --> Zustand des Systems im aktuellen Zeitschritt
    - erzeugt eine Sammlung aller Kennzahlen der gesamten Simulation
    """

    def __init__(self, kwp_pv_anlage: int, kapazitaet_energiespeicher:int, jahreszahl_strompreise:int):
        self.peak_leistung_pv_anlage = kwp_pv_anlage # hole aus pv_anlage.py bzw. main.py
        self.kapazitaet_energiespeicher = kapazitaet_energiespeicher # hole aus energiespeicher.py bzw. main.py
        self.jahreszahl_strompreise = jahreszahl_strompreise # hole aus strompreis.py bzw. main.py

        self.einspeiseverguetung_kumuliert = 0
        self.stromkosten_kumuliert = 0
        self.bilanz_verguetung_vs_stromkosten = 0
        self.ertrag_pv_kumuliert = 0
        self.gesamtverbrauch_haushalt_kumuliert = 0
        self.einspeisung_ins_netz_kumuliert = 0
        self.bezug_aus_netz_kumuliert = 0
        self.speicher_geladen_kumuliert = 0
        self.speicher_entladen_kumuliert = 0
        self.netz_nicht_einspeisbar_kumuliert = 0

        self.zustandsvektor = {}
        self.kennzahlen_system = {}
    
    
    def erstelle_zustandsvektor_des_systems_fuer_zeitschritt(
            self, aktueller_zeitschritt:int, aktuelle_zeit:datetime, 
            aktueller_pv_ertrag:float, aktueller_gesamtverbrauch_haushalt:float, 
            aktueller_strompreis:float, aktuelle_einspeiseverguetung:float, 
            aktueller_ladestand_speicher: float, aktuelle_restkapazitaet_speicher_laden: float,
            aktuelle_restkapazitaet_speicher_ENTladen: float,
            speicher_geladen_in_zeitschritt: float,
            speicher_ENTladen_in_zeitschritt: float, 
            einspeisung_netz_in_zeitschritt: float, bezug_netz_in_zeitschritt: float,
            nicht_einspeisbar_netz_in_zeitschritt: float,
            einschaltbare_verbraucher: list,
            ):
        

        self.zustandsvektor = {
            konstanten.ZEITSCHRITT_AKTUELL: aktueller_zeitschritt,
            konstanten.DATUM_UHRZEIT_AKTUELL: aktuelle_zeit,
            konstanten.PV_ERTRAG_AKTUELL_KWH: aktueller_pv_ertrag,
            konstanten.STROMPREIS_AKTUELL_EUR_MWH: aktueller_strompreis,
            konstanten.EINSPEISEVERGUETUNG_AKTUELL_CT_KWH: aktuelle_einspeiseverguetung,
            konstanten.GESAMTVERBRAUCH_HAUSHALT_AKTUELL_KWH: aktueller_gesamtverbrauch_haushalt,
            konstanten.ENERGIEBILANZ_AKTUELL_KWH: aktueller_gesamtverbrauch_haushalt - aktueller_pv_ertrag,
            konstanten.LADESTAND_SPEICHER_AKTUELL_KWH: aktueller_ladestand_speicher,
            konstanten.LADBARE_RESTKAPAZITAET_SPEICHER_AKTUELL_KWH : aktuelle_restkapazitaet_speicher_laden,
            konstanten.ENTLADBARE_RESTKAPAZITAET_SPEICHER_AKTUELL_KWH : aktuelle_restkapazitaet_speicher_ENTladen,
            konstanten.SPEICHER_MENGE_GELADEN_ZEITSCHRITT_KWH: speicher_geladen_in_zeitschritt,
            konstanten.SPEICHER_MENGE_ENTLADEN_ZEITSCHRITT_KWH: speicher_ENTladen_in_zeitschritt,
            konstanten.NETZ_MENGE_EINSPEISUNG_ZEITSCHRITT_KWH: einspeisung_netz_in_zeitschritt,
            konstanten.NETZ_MENGE_NICHT_EINSPEISBAR_ZEITSCHRITT_KWH: nicht_einspeisbar_netz_in_zeitschritt,
            konstanten.NETZ_BEZUG_MENGE_ZEITSCHRITT_KWH: bezug_netz_in_zeitschritt,
            konstanten.STROMKOSTEN_GENERIERT_ZEITSCHRITT_CT: aktueller_strompreis/10 * bezug_netz_in_zeitschritt,
            konstanten.EINSPEISEVERGUETUNG_GENERIERT_ZEITSCHRITT_CT: aktuelle_einspeiseverguetung * einspeisung_netz_in_zeitschritt,
            konstanten.EINSCHALTBARE_VERBRAUCHER: einschaltbare_verbraucher

        }
        return self.zustandsvektor


    def aktualisiere_kennzahlen_des_systems(self):
        """
        Akkumulation aller Kennzahlen pro Zeitschritt aus Zustandsvektor (self).
        1x ausgeben am Ende der Simulation.
        """

        self.einspeiseverguetung_kumuliert += self.zustandsvektor[konstanten.EINSPEISEVERGUETUNG_GENERIERT_ZEITSCHRITT_CT]  # in ct
        self.stromkosten_kumuliert += self.zustandsvektor[konstanten.STROMKOSTEN_GENERIERT_ZEITSCHRITT_CT]  # in ct
        self.bilanz_verguetung_vs_stromkosten = self.einspeiseverguetung_kumuliert - self.stromkosten_kumuliert  # in ct
        self.ertrag_pv_kumuliert += self.zustandsvektor[konstanten.PV_ERTRAG_AKTUELL_KWH]
        self.gesamtverbrauch_haushalt_kumuliert += self.zustandsvektor[konstanten.GESAMTVERBRAUCH_HAUSHALT_AKTUELL_KWH]
        self.einspeisung_ins_netz_kumuliert += self.zustandsvektor[konstanten.NETZ_MENGE_EINSPEISUNG_ZEITSCHRITT_KWH]
        self.netz_nicht_einspeisbar_kumuliert += self.zustandsvektor[konstanten.NETZ_MENGE_NICHT_EINSPEISBAR_ZEITSCHRITT_KWH]
        self.bezug_aus_netz_kumuliert += self.zustandsvektor[konstanten.NETZ_BEZUG_MENGE_ZEITSCHRITT_KWH]
        self.speicher_geladen_kumuliert += self.zustandsvektor[konstanten.SPEICHER_MENGE_GELADEN_ZEITSCHRITT_KWH]
        self.speicher_entladen_kumuliert += self.zustandsvektor[konstanten.SPEICHER_MENGE_ENTLADEN_ZEITSCHRITT_KWH]


    def get_kennzahlen_des_systems(self):
        """
        Für FINALE Gesamtauswertung der Simulation.\n
        Rückgabe aller kumulierten Werte bis zum aktuellen Zeitschritt.\n
        """
        self.kennzahlen_system = {
            'peak_leistung_pv_anlage_kWp': self.peak_leistung_pv_anlage,
            'kapazitaet_energiespeicher_kWh': self.kapazitaet_energiespeicher,
            'jahreszahl_strompreise': self.jahreszahl_strompreise,
            'einspeiseverguetung_kum_ct': self.einspeiseverguetung_kumuliert,
            'stromkosten_kum_ct': self.stromkosten_kumuliert,
            'bilanz_kum_ct': self.bilanz_verguetung_vs_stromkosten,
            'ertrag_pv_kum_kWh': self.ertrag_pv_kumuliert,
            'verbrauch_haushalt_kum_kWh': self.gesamtverbrauch_haushalt_kumuliert,
            'einspeisung_netz_kum_kWh': self.einspeisung_ins_netz_kumuliert,
            'nicht_einspeisbar_netz_kum_kWh': self.netz_nicht_einspeisbar_kumuliert,
            'bezug_netz_kum_kWh': self.bezug_aus_netz_kumuliert,
            'speicher_geladen_kum_kWh': self.speicher_geladen_kumuliert,
            'speicher_entladen_kum_kWh': self.speicher_entladen_kumuliert
        }
        return self.kennzahlen_system


    def erstelle_kennzahlen_csv_datei(self):
            
            BASE_DIR = Path(__file__).parent.resolve()
            csv_dir = BASE_DIR.parent / "csv-output"
            csv_dir.mkdir(exist_ok=True)
            
            zeitstempel = datetime.now().strftime("%Y%m%d_%H%M%S")
            dateiname = f"pv_{self.kennzahlen_system['peak_leistung_pv_anlage_kWp']}_" \
                f"speicher_{self.kennzahlen_system['kapazitaet_energiespeicher_kWh']}_" \
                f"strompreisjahr_{self.kennzahlen_system['jahreszahl_strompreise']}-" \
                f"{zeitstempel}.csv"
            
            dateipfad = csv_dir / dateiname
                
            with open(dateipfad, 'w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.kennzahlen_system.keys())
                writer.writeheader()
                writer.writerow(self.kennzahlen_system)
            
            meldung_csv_datei = f"Kennzahlen der Simulation wurden als CSV-Datei angelegt in {dateipfad}"
            return meldung_csv_datei

