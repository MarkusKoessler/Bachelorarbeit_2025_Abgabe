"""
Alle Funktionalitäten, um csv-Dateien zu importiern und für die weitere Verarbeitung
in der Simulation anzupassen.
Die erste Spalte soll immer korrekte datetime-Objekte in aufsteigender Sortierung
enthalten.
Im Ordner "meta_data" sollen nur csv-Dateien liegen, die von den Modulen & Methoden der
Simulation direkt verarbeitet werden können.
"""

# from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path


# =================== Pfade plattformunabhängig aufbauen ===================
BASE_DIR = Path(__file__).parent.resolve()

# =================== CSV-Parameter ===================

# Bezogene Datensätze einlesen für Aufbereitung "./input_data"
# Rohdaten müssen in input_data vorhanden sein.
# --> Für geänderte Datenbasis sind die Pfade und Dateinamen entsprechend anzupassen!

datenbasis_download = BASE_DIR.parent / "input_data" / "household_data_1min_singleindex_filtered.csv"
strommarktdaten_download_2021 = BASE_DIR.parent / "input_data" / "grosshandelspreise_strommarkt_2021_Viertelstunde_2025_05_10_01.csv"
strommarktdaten_download_2022 = BASE_DIR.parent / "input_data" / "grosshandelspreise_strommarkt_2022_Viertelstunde_2025_05_10_01.csv"
strommarktdaten_download_2024 = BASE_DIR.parent / "input_data" / "grosshandelspreise_strommarkt_2024_Viertelstunde_2025_05_10_01.csv"



# Aufbereitete Arbeitsdatensätze ablegen "./meta_data"

pv_daten_simulation = BASE_DIR.parent / "meta_data" / "pv_daten_simulation.csv"
verbrauchsdaten_simulation_haushalt_1 = BASE_DIR.parent / "meta_data" / "verbraucher_daten_simulation_haushalt_1.csv"
verbrauchsdaten_simulation_haushalt_2 = BASE_DIR.parent / "meta_data" / "verbraucher_daten_simulation_haushalt_2.csv"
verbrauchsdaten_simulation_haushalt_3 = BASE_DIR.parent / "meta_data" / "verbraucher_daten_simulation_haushalt_3.csv"
strommarktdaten_simulation_2021 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2021_simulation.csv"
strommarktdaten_simulation_2022 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2022_simulation.csv"
strommarktdaten_simulation_2024 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2024_simulation.csv"


# Listen für Konvertierung von Spaltennamen
    # PV-Ertragswerte
pv_spalten_ursprung = ['utc_timestamp', 'DE_KN_residential1_pv', 'DE_KN_residential4_pv', 'DE_KN_residential6_pv']
pv_spalten_neu = ['zeit','pv_ertrag_haus_1', 'pv_ertrag_haus_2', 'pv_ertrag_haus_3']
    # Verbraucherwerte
verbrauch_spalten_ursprung_haushalt_1 = ['utc_timestamp', 'DE_KN_residential1_dishwasher', 'DE_KN_residential1_freezer', 'DE_KN_residential1_heat_pump', 
 'DE_KN_residential1_washing_machine']
verbrauch_spalten_neu_haushalt_1 = ['zeit', 'spuelmaschine', 'gefrierschrank', 'waermepumpe', 'waschmaschine']
verbrauch_spalten_ursprung_haushalt_2 = ['utc_timestamp','DE_KN_residential4_dishwasher', 'DE_KN_residential4_ev', 'DE_KN_residential4_freezer', 
 'DE_KN_residential4_heat_pump', 'DE_KN_residential4_refrigerator', 'DE_KN_residential4_washing_machine']
verbrauch_spalten_neu_haushalt_2 = ['zeit', 'spuelmaschine', 'elektroauto', 'gefrierschrank', 'waermepumpe', 'kuehlschrank', 'waschmaschine']
verbrauch_spalten_ursprung_haushalt_3 = ['utc_timestamp','DE_KN_residential6_circulation_pump', 'DE_KN_residential6_dishwasher', 
 'DE_KN_residential6_freezer', 'DE_KN_residential6_washing_machine']
verbrauch_spalten_neu_haushalt_3 = ['zeit', 'umwaelzpumpe', 'spuelmaschine', 'gefrierschrank', 'waschmaschine']
    # Strompreise EPEX-Spot
spalten_strompreis_ursprung = ['Datum von', 'Deutschland/Luxemburg [€/MWh] Originalauflösungen']
spalten_strompreis_neu = ['zeit', 'strompreis [EUR/MWh]']

# =============== Funktionsdefinitionen ==============================

def pruefe_datetime_spalte(df):
    # # Benenne die erste Spalte um, falls sie keinen Namen hat
    # if df.columns[0] != 'datetime':
    #     df = df.rename(columns={df.columns[0]: 'datetime'})
    
    # Alle Werte der ersten Splate [0] sollen datetime-Objekte sein
    if not pd.api.types.is_datetime64_any_dtype(df.iloc[:, 0]):
        print(f"Fehler: Die erste Spalte von {df} enthält keine datetime-Objekte.")
        return False
    else:
        print("Datetime-Format passt")

    # Alle Werte in der Spalte sollen chronologisch aufsteigend sortiert sein
    if not df.iloc[:, 0].is_monotonic_increasing:
        print(f"Fehler: Die datetime-Werte von {df} sind nicht aufsteigend sortiert.")
        return False
    else:
        print("monoton aufsteigend passt")

    # Erster Eintrag soll sein (unabhängig vom Jahr): 01.01., 00:01
    erster = df.iloc[0, 0]
    if not (erster.day == 1 and erster.month == 1 and erster.hour == 0 and erster.minute == 1):
        print(f"Fehler: Der erste Eintrag von {df} ist {erster}, erwartet wurde 01-01 00:01.")
        return False
    else:
        print("start bei 1.1. 00:01 passt")

    # Letzter Eintrag soll sein (unabhängig vom Jahr): 31.12., 23:59
    letzter = df.iloc[-1, 0]
    if not (letzter.day == 31 and letzter.month == 12 and letzter.hour == 23 and letzter.minute == 59):
        print(f" Fehler: Der letzte Eintrag von {df} ist {letzter}, erwartet wurde 12-31 23:59.")
        return False
    else:
        print("Ende bei 31.12 23:59 passt")

    # print(f" {df} scheint alle Bedingungen für die erste Spalte (datetime-Objekte) zu erfüllen.")
    return True


def csv_einlesen_konvertieren_speichern(eingabedatei, ausgabedatei, spalten_uebernommen, spalten_namen_neu):
    """Einlesen einer CSV-Datei 'eingabedatei'
    Speichern einer neuen, konvertierten CSV-Datei 'ausgabedatei'\n
    Übernehmen nur der Spalten der Liste 'spalten_uebernommen'\n
    Umbenennen der Spalten in Namen der Liste 'spalten_namen_neu'\n
    Wegen zip & dict müssen gleich viele Elemente in 'spalten_uebernommen' und 'spalten_namen_neu' sein\n
    Es erfolgt eine automatische Umwandlung von kumulierten Werten über den gesamten Zeitraum
    hin zu Differenzwerten pro Zeiteinheit (In der Ausgangsdatei sind die Werte kumuliert über die gesamte Laufzeit und
    der Startzeitpunkt der Erfassung (Wert = 0) ist pro Gerät/Anlage unterschiedlich
    und auch nicht am Jahresanfang des ausgewählten Zeitbereichs)
    """
    # CSV-Datei einlesen, aber nur die relevanten Spalten 
    df = pd.read_csv(eingabedatei, usecols=spalten_uebernommen)
    print(f"Einlesen der CSV-Datei {eingabedatei}")
    print(f"CSV-Datei wird umgewandelt für Simulation.")

    # Sicherstellen, dass erste Spalte datetime-Objekte enthält, ansonsten konvertieren:
    erste_spalte = spalten_uebernommen[0]
    if not pd.api.types.is_datetime64_any_dtype(df[erste_spalte]):
        print("Erste Spalte enthält keine DateTime-Objkete. Wird konvertiert.")
        df[erste_spalte] = pd.to_datetime(df[erste_spalte], errors='coerce').dt.tz_localize(None)
    # Warnung, falls ungültige Werte entstanden sind
        anz_nat = df[erste_spalte].isna().sum()
        if anz_nat > 0:
            print(f"Achtung: {anz_nat} ungültige Datumswerte konnten nicht konvertiert werden und wurden als NaT gesetzt.")
    # ggf. entfernen aller Zeilen mit ungültigen Zeitwerten:
    # df = df.dropna(subset=[erste_spalte]).reset_index(drop=True)



    df_diff = df.copy()
    
    # Für alle Spalten ausser der ersten (=Zeit) Differenz zu vorheriger Zeile bilden
    df_diff[erste_spalte] = df[erste_spalte]
    for spalte in df.columns[1:]:
        df_diff[spalte] = df[spalte].diff()
    # in erste Zeile Wert=0 setzen, weil diff() dort NaN liefert
    df_diff.fillna(0, inplace=True)

     # Spalten umbenennen
     # zip(1, 2) verbindet Listen 1 und 2 paarweise zu Tupeln
     # dict() wandelt Tupel in Dictionary um
     # umbennen dann mit .rename()
    umbenennung = dict(zip(spalten_uebernommen, spalten_namen_neu))
    df = df_diff.rename(columns=umbenennung)

    # Die erste Zeile entfernen und die zweite zur neuen ersten machen
    # Simulation beginnt bei Zeitwert "01-01 00:01:00", nicht bei "01-01 00:00:00"
    df = df.drop(df.index[0]).reset_index(drop=True)

    # ANMERKUNG: statt erste Zeile zu entfernen und INdex zu ändern, lieber
    # bei Simulation erst in Zeile 2 (Index = 1) starten!
 
    # Neue CSV-Datei als Basis für Simulation schreiben
    
    if pruefe_datetime_spalte(df):
        df.to_csv(ausgabedatei, index=False) 
        print(f"Neue CSV-Datei gespeichert unter: {ausgabedatei}")


def csv_einlesen_konvertieren_speichern_strompreise(eingabedatei, ausgabedatei, spalten_uebernommen, spalten_namen_neu):
    """Einlesen einer CSV-Datei 'eingabedatei'
    Speichern einer neuen, konvertierten CSV-Datei 'ausgabedatei'\n
    Übernehmen nur der Spalten der Liste 'spalten_uebernommen'\n
    Umbenennen der Spalten in Namen der Liste 'spalten_namen_neu'\n
    Wegen zip & dict müssen gleich viele Elemente in 'spalten_uebernommen' und 'spalten_namen_neu' sein\n
    
    Von www.SMARD.de generierte Datensätze verwenden ; als Seperator!
    """
    # CSV-Datei einlesen, aber nur die relevanten Spalten
    df = pd.read_csv(eingabedatei, sep=';', usecols=spalten_uebernommen)
    print(f"Einlesen der CSV-Datei {eingabedatei}")
    print(f"CSV-Datei wird umgewandelt für Simulation.")

 # Sicherstellen, dass erste Spalte datetime-Objekte enthält, ansonsten konvertieren:
    erste_spalte = spalten_uebernommen[0]
    if not pd.api.types.is_datetime64_any_dtype(df[erste_spalte]):
        print("Erste Spalte enthält keine DateTime-Objkete. Wird konvertiert.")
        df[erste_spalte] = pd.to_datetime(df[erste_spalte], format="%d.%m.%Y %H:%M", errors='coerce')
    # Warnung, falls ungültige Werte entstanden sind
        anz_nat = df[erste_spalte].isna().sum()
        if anz_nat > 0:
            print(f"Achtung: {anz_nat} ungültige Datumswerte konnten nicht konvertiert werden und wurden als NaT gesetzt.")
    # ggf. entfernen aller Zeilen mit ungültigen Zeitwerten:
    # df = df.dropna(subset=[erste_spalte]).reset_index(drop=True)

    # Spalten umbenennen
    # zip(1, 2) verbindet Listen 1 und 2 paarweise zu Tupeln
    # dict() wandelt Tupel in Dictionary um
    # umbennen dann mit .rename()
    umbenennung = dict(zip(spalten_uebernommen, spalten_namen_neu))
    df = df.rename(columns=umbenennung)

    # Einträge "-" durch NaN ersetzen, damit Pandas sie als fehlend interpretiert
    # und dann mittels "ForwardFill NaN durch letzten gültigen Wert ersetzen"
    # Kommas durch Punkte ersetzen für spätere Rechenoperationen als floats
    anzahl_spalten = len(df.columns)
    for col in df.columns[1:]:
        if df[col].dtype == object:
            df[col] = df[col].replace('-', np.nan)  
            df[col] = df[col].str.replace(',', '.', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')
            df[col] = df[col].ffill()
        
    # Duplikate entfernen wegen Sommer-/Winterzeitumstellung 27. März und 31. Oktober:
    df = df.drop_duplicates(subset=['zeit'], keep='first')

    #15-Minuten-Intervalle auf 1-Minuten-Intervalle erweitern, Werte vorwärts auffüllen:
    df.set_index('zeit', inplace=True)
    df = df.resample('1min').ffill()
    df = df.reset_index()

    # fehlende Zeiten und Werte für die letzten 14 Minuten des Jahres erstellen und anfügen:
    letzte_zeit = df['zeit'].iloc[-1]
    letzter_preis = df['strompreis [EUR/MWh]'].iloc[-1]
    neue_zeiten = pd.date_range(start=letzte_zeit + pd.Timedelta(minutes=1), periods=14, freq='1min')
    df_14_dazu = pd.DataFrame({
    'zeit': neue_zeiten,
    'strompreis [EUR/MWh]': [letzter_preis]*14
    })
    df = pd.concat([df, df_14_dazu], ignore_index=True)
    
    # Die erste Zeile entfernen und die zweite zur neuen ersten machen
    # Simulation beginnt bei Zeitwert "01-01 00:01:00", nicht bei "01-01 00:00:00"
    df = df.drop(df.index[0]).reset_index(drop=True)
    
    # ANMERKUNG: statt erste Zeile zu entfernen und INdex zu ändern, lieber
    # bei Simulation erst in Zeile 2 (Index = 1) starten?

    # Neue CSV-Datei als Basis für Simulation schreiben
    if pruefe_datetime_spalte(df):
        df.to_csv(ausgabedatei, index=False) 
        print(f"Neue CSV-Datei gespeichert unter: {ausgabedatei}")


def csv_import():

    # PV-Daten
    csv_einlesen_konvertieren_speichern(datenbasis_download, pv_daten_simulation, pv_spalten_ursprung, pv_spalten_neu)

    # Verbraucherdaten
    csv_einlesen_konvertieren_speichern(datenbasis_download, verbrauchsdaten_simulation_haushalt_1, verbrauch_spalten_ursprung_haushalt_1, verbrauch_spalten_neu_haushalt_1)
    csv_einlesen_konvertieren_speichern(datenbasis_download, verbrauchsdaten_simulation_haushalt_2, verbrauch_spalten_ursprung_haushalt_2, verbrauch_spalten_neu_haushalt_2)
    csv_einlesen_konvertieren_speichern(datenbasis_download, verbrauchsdaten_simulation_haushalt_3, verbrauch_spalten_ursprung_haushalt_3, verbrauch_spalten_neu_haushalt_3)

    # Strommarktdaten
    csv_einlesen_konvertieren_speichern_strompreise(strommarktdaten_download_2021, 
                                                        strommarktdaten_simulation_2021, 
                                                        spalten_strompreis_ursprung, spalten_strompreis_neu)
    csv_einlesen_konvertieren_speichern_strompreise(strommarktdaten_download_2022, 
                                                        strommarktdaten_simulation_2022, 
                                                        spalten_strompreis_ursprung, spalten_strompreis_neu)
    csv_einlesen_konvertieren_speichern_strompreise(strommarktdaten_download_2024, 
                                                        strommarktdaten_simulation_2024, 
                                                        spalten_strompreis_ursprung, spalten_strompreis_neu)
