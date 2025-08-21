"""
Konstanten für die Kommunikation zwischen main.py, ems.py und RL-Agenten
Für die relevanten Observations, die im Zustandsvektor (Messeinrichtung) 
als dict gespeichert sind, werden die notwendigen Keys des Dictionary
als Konstanten definiert.

Dieses Modul konstanten.py muss entsprechend in ems.py, messeinrichtung.py 
und main.py importiert werden bzw. die einzelnen Konstanten über 
from konstanten import ENERGIEBILANZ, STROMPREIS, ...

VORTEILE: 
- einheitliche Kommunikation 
- Änderung der Key-Namen nur an einer Stelle (hier) nötig
"""

ZEITSCHRITT_AKTUELL = "zeitschritt_aktuell"
DATUM_UHRZEIT_AKTUELL = "datum_uhrzeit_aktuell"
PV_ERTRAG_AKTUELL_KWH = "pv_ertrag_aktuell_kWh"
STROMPREIS_AKTUELL_EUR_MWH = "strompreis_aktuell_EUR/MWh"
EINSPEISEVERGUETUNG_AKTUELL_CT_KWH = "einspeiseverguetung_aktuell_ct/kWh"
GESAMTVERBRAUCH_HAUSHALT_AKTUELL_KWH = "gesamtverbrauch_haushalt_aktuell_kWh"
ENERGIEBILANZ_AKTUELL_KWH = "energiebilanz_aktuell_kWh"
LADESTAND_SPEICHER_AKTUELL_KWH = "ladestand_speicher_aktuell_kWh"
LADBARE_RESTKAPAZITAET_SPEICHER_AKTUELL_KWH = "ladbare_restkapazitaet_speicher_aktuell_kWh"
ENTLADBARE_RESTKAPAZITAET_SPEICHER_AKTUELL_KWH = "ENTladbare_restkapazitaet_speicher_aktuell_kWh"
SPEICHER_MENGE_GELADEN_ZEITSCHRITT_KWH = "speicher_menge_geladen_zeitschritt_kWh"
SPEICHER_MENGE_ENTLADEN_ZEITSCHRITT_KWH = "speicher_menge_ENTladen_zeitschritt_kWh"
NETZ_MENGE_EINSPEISUNG_ZEITSCHRITT_KWH = "netz_menge_einspeisung_zeitschritt_kWh"
NETZ_MENGE_NICHT_EINSPEISBAR_ZEITSCHRITT_KWH = "netz_menge_nicht_einspeisbar_zeitschritt_kWh"
NETZ_BEZUG_MENGE_ZEITSCHRITT_KWH = "netz_bezug_menge_zeitschritt_kWh"
STROMKOSTEN_GENERIERT_ZEITSCHRITT_CT = "stromkosten_generiert_zeitschritt_ct"
EINSPEISEVERGUETUNG_GENERIERT_ZEITSCHRITT_CT = "einspeiseverguetung_generiert_zeitschritt_ct"
EINSCHALTBARE_VERBRAUCHER = "einschaltbare_verbraucher"
