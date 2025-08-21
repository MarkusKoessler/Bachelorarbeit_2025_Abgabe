"""
Einstieg ins Programm. Simulation starten über Aufruf von main.py
"""

import os
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime # u. a. für Zeitstempelerstellung zum Speichern

import csv_import as csvi
import ems
import energiespeicher
import haushalt
import messeinrichtung
import netzanschluss
import pv_anlage
import zeit


# ======= Konstante = True setzen, wenn Parameter über UI eingegeben werden sollen,
# = False setzen, wenn Parametereingabe im Code erfolgen soll =======

BENUTZEREINGABE = True
# BENUTZEREINGABE = False

# ======= ======= ======= =======

# Pfadangaben plattformunabhängig aufbauen
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)

BASE_DIR = Path(__file__).parent.resolve()

JAHRESVERBRAUCH_GESAMT = float(3500) # kWh, Durchschnitt für eine 3-köpfige Familie mit Sparsamkeit Klasse D

# ========================== Simulations-Parameter direkt auswählen ==========================
if BENUTZEREINGABE == False:
    pv_anlage_nummer = 1 # wähle aus {1, 2, 3}
    strompreis_jahr = '2022' # wähle aus {'2021', '2022', '2024'}
    ems_typ = 1 # wähle aus {0, 1, 2, 3}
    speicher_skalierungsfaktor = 0.0 # wähle aus {0.0 ... x.x} "Speicherkapazität in kWh = SKALIERUNGSFAKTOR * kWp-PV-Anlage"
# ========================== ========================== ==========================

# ========================== Simulations-Parameter über Benutzereingabe abfragen ======================== 
if BENUTZEREINGABE == True:
    while True:
        pv_anlage_nummer = int(input("Nummer der PV-Anlage eingeben: 1, 2, 3 --> 1:= 10 kWp, 2:= 11 kWp, 3:= 9kWp\t>"))
        strompreis_jahr = input("Jahreszahl für Strompreisbasis auswählen: 2021, 2022, 2024\t>")
        ems_typ = int(input("Energiemanagementsystem (EMS) wählen: 0, 1, 2, 3\t>")) 
        speicher_skalierungsfaktor = float(input("Skalierungsfaktor für Energiespeicher auswählen: 0.0 bis x.x --> Speicherkapazität in kWh = SKALIERUNGSFAKTOR * kWp-PV-Anlage ;0.0 := keine Batterie.\t>"))

        if 1 <= pv_anlage_nummer <= 3 and strompreis_jahr in ['2021', '2022', '2024'] and 0 <= ems_typ <= 3 and speicher_skalierungsfaktor >= 0.0:
            break
        else:
            print("Ungültige Parametereingaben. Bitte die gültigen Wertebereiche beachten!")

# ========================== ========================== ==========================

info_string_simulationsparameter = ( 
    f"PV-Anlage {pv_anlage_nummer}, "
    f"Jahreszahl-Strompreise {strompreis_jahr}, "
    f"Dimensionierungsfaktor Energiespeicher {speicher_skalierungsfaktor}-fach, "
    f"EMS-Typ {ems_typ}"
)

print(f"\nSimulation gestartet mit Parametern:\n{info_string_simulationsparameter}\n")


# ========================== UMLEITUNG ALLER AUSGABEN IN DATEIEN ======================== 

zeitstempel = datetime.now().strftime("%Y%m%d_%H%M%S")

# Umleitung der Ausgaben
ausgabedateien_ordner = os.path.join(PARENT_DIR, "ausgabedateien")
os.makedirs(ausgabedateien_ordner, exist_ok=True)
ausgabedatei = f"ausgabe-{zeitstempel}.txt"
pfad_ausgabedatei = os.path.join(ausgabedateien_ordner, ausgabedatei)

datei = open(pfad_ausgabedatei, "w")
# CLOSE am Dateiende NICHT VERGESSEN!!!!
sys.stdout = datei
    


# ============== Datensätze als CSV-Dateien einlesen und für Simulation umwandeln =================

# csvi.csv_import() nur ausführen, wenn Rohdaten vorliegen und umgewandelt werden müssen
# ansonsten wird mit Datensätzen in "./meta_data" gearbeitet
# Dafür die folgende Zeile aktivieren:

# ************************
csvi.csv_import()
# ************************

# Wenn Meta-Daten generiert wurden, dann Zeile wieder auskommentieren
# -> Log bleibt kürzer
# -> Laufzeit deutlich schneller

# ============== ==============================  =================


csv_pv_anlagen = BASE_DIR.parent / "meta_data" / "pv_daten_simulation.csv"
csv_strompreise_2021 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2021_simulation.csv"
csv_strompreise_2022 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2022_simulation.csv"
csv_strompreise_2024 = BASE_DIR.parent / "meta_data" / "strommarktdaten_2024_simulation.csv"

jahresdaten_strompreise = {
    '2021': csv_strompreise_2021,
    '2022': csv_strompreise_2022,
    '2024': csv_strompreise_2024
}

 
print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
print("Arbeitsverzeichnis:", os.getcwd())
print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")
print("~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~")


# ============== Zeitserie eines Jahres für die Simulation erstellen ===================

# ACHTUNG SCHALTJAHRE: z. B. 2016 ist ein Schaltjahr --> 29. Februar !!!
# für Erstellung kein Schaltjahr wählen --> Schalttage werden dann auch in csv-Daten nicht 
# berücksichtigt
liste_zeitserie_jahresverlauf = zeit.erstelle_zeitserie(start_jahr=2025, intervall='1min')



# ============== Für Simulation benötigte Klassen aus den Modulen instanziieren ===================

simulierte_pv_anlage = pv_anlage.PVAnlage(csv_pv_anlagen, pv_anlage_nummer) 
simulierter_netzanschluss = netzanschluss.Netzanschluss(jahresdaten_strompreise[strompreis_jahr]) 
simulierter_batteriespeicher = energiespeicher.Energiespeicher(simulierte_pv_anlage.get_kwpeak(), speicher_skalierungsfaktor)

musterhaushalt_3500kWh = haushalt.Haushalt(JAHRESVERBRAUCH_GESAMT)
musterhaushalt_3500kWh.initialisiere_haushalt()
messeinrichtung_haushalt = messeinrichtung.Messeinrichtung(simulierte_pv_anlage.get_kwpeak(), 
                                                           simulierter_batteriespeicher.get_nutzkapazitaet(), 
                                                           simulierter_netzanschluss.get_jahreszahl_strompreis()
                                                           )

verwendetes_ems = ems.EnergieManagementSystem(simulierter_batteriespeicher, musterhaushalt_3500kWh, simulierter_netzanschluss, ems_typ)


for i in range(0, len(liste_zeitserie_jahresverlauf)): # bei range() ist der Endwert exklusiv --> +1 !
    
    musterhaushalt_3500kWh.aktualisiere_haushalt(i)  
    
    print("#"*30)        
    
    print(messeinrichtung_haushalt.erstelle_zustandsvektor_des_systems_fuer_zeitschritt(
        i, liste_zeitserie_jahresverlauf[i], simulierte_pv_anlage.get_ertrag_pro_zeitschritt(i),
        musterhaushalt_3500kWh.get_gesamtverbrauch_pro_zeitschritt(), 
        simulierter_netzanschluss.get_strompreis_zum_zeitpunkt(i), 
        simulierter_netzanschluss.get_einspeiseverguetung(i), simulierter_batteriespeicher.get_ladestand(),
        simulierter_batteriespeicher.get_restkapazitaet_zum_laden(), 
        simulierter_batteriespeicher.get_restkapazitaet_zum_ENTladen(), 
        simulierter_batteriespeicher.get_menge_zuletzt_geladen(),
        simulierter_batteriespeicher.get_menge_zuletzt_ENTladen(), 
        simulierter_netzanschluss.get_menge_zuletzt_eingespeist(),
        simulierter_netzanschluss.get_menge_zuletzt_bezogen(),
        simulierter_netzanschluss.get_menge_zuletzt_nicht_einspeisbar(),
        musterhaushalt_3500kWh.get_einschaltbare_verbraucher()
        )
    )

    observations = messeinrichtung_haushalt.zustandsvektor

    verwendetes_ems.walte_deines_amtes(observations)

    messeinrichtung_haushalt.aktualisiere_kennzahlen_des_systems()

    print(messeinrichtung_haushalt.get_kennzahlen_des_systems())

    print("***********************")
    print("***********************")
    

# ========================== AUSGABE-UMLEITUNG IN DATEIEN ZURÜCKSETZEN ======================== 

sys.stdout = sys.__stdout__
datei.close()


print(f"\nSimulation durchgelaufen mit Parametern:\n{info_string_simulationsparameter}\n")
print(messeinrichtung_haushalt.erstelle_kennzahlen_csv_datei())
print(f"Alle Ausgaben in {pfad_ausgabedatei}")
