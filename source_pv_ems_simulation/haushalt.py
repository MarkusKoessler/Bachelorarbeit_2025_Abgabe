# Modellierung und Simulation des Haushalts mit Verbrauchern
"""
je nach Tageszeit/Wochentag/Jahreszeit werden Verbraucher ein-/ausgeschaltet

Für EMS_Typen ohne VErbraucheransteuerung sollten für Waschmaschine/Trockner und
Spülmaschine die entsprechenden Code-Passagen ein-/auskommentiert werden (siehe dort).

Elektroauto: Um einen Haushalt ohne E-AUto zu simulieren, die entsprechenden Code-Passagen
auskommentieren (siehe dort)

"""

import math
from enum import IntEnum

import verbraucher


# ========= Zeitkonstanten für Simulation ==========
STUNDE = 60 # für Zeitschritte 1 Minute
TAG = 24 * STUNDE # = 1440 für Zeitschritte 1 Minute
WOCHE = 7 * TAG # = 10080 für 7 Tage
MONAT_28 = 28 * TAG # = 40320; 1x -> Februar
MONAT_30 = 30 * TAG # = 43200; 4x -> April, Juni, September, November
MONAT_31 = 31 * TAG # = 44640; 7x -> Januar, März, Mai, Juli, August, Oktober, Dezember
JAHR = 365 * TAG - 1 # = 525600 - 1; Simulation startet am 1.1. um 00:01 nicht um 00:00

ZEITSCHRITTE_PRO_JAHR = 525599 # TODO aus Modul zeit.py holen/empfangen

class Monat(IntEnum):
    JANUAR_01 = 0 # 01.01. 00:01
    FEBRUAR_01 = JANUAR_01 + 31 * TAG - 1 # 01.02. 00:00
    MAERZ_01 = FEBRUAR_01 + 28 * TAG # 01.03. 00:00
    # MAERZ_01 = FEBRUAR_01 + 29 * TAG # 01.03. 00:00 für Schaltjahr mit 29. Februar!
    APRIL_01 = MAERZ_01 + 31 * TAG # 01.04. 00:00
    MAI_01 = APRIL_01 + 30 * TAG # 01.05. 00:00
    JUNI_01 = MAI_01 + 31 * TAG # 01.06. 00:00
    JULI_01 = JUNI_01 + 30 * TAG # 01.07. 00:00
    AUGUST_01 = JULI_01 + 31 * TAG # 01.08. 00:00
    SEPTEMBER_01 = AUGUST_01 + 31 * TAG # 01.09. 00:00
    OKTOBER_01 = SEPTEMBER_01 + 30 * TAG # 01.10. 00:00
    NOVEMBER_01 = OKTOBER_01 + 31 * TAG # 01.11. 00:00
    DEZEMBER_01 = NOVEMBER_01 + 30 * TAG # 01.12. 00:00
# =========    ==========


class Haushalt:
    """
    Ein Haushalt setzt sich aus Instanzen verschiedener Verbraucher zusammen
    Hier werden verschiedene Listen mit Verbraucherinstanzen geführt, dabei
    erfolgt die Verwaltung (append/remove) durch die Methode aktualisiere_haushalt() 
    am Ende jedes Zeitschritts.

    -> laueft = [welche Verbraucehr laufen aktuell?] 
    -> bereit = [laufen aktuell nicht, sollen/können aber gestartet werden --> evtl. nach Priorität]
    -> geblockt = [Verbraucher, die nicht gestartet werden können, weil z. B. nur alle paar Tage sinnvoll]
    -> Zugehörigkeit zu einzelnen Listen werden über die Counter der Verbraucher bestimmt

    ruhezeitdauer_1_in_zeitschritten = zeitschritte_nicht_nutzbar = Counter_geblockt
    ruhezeitdauer_2_in_zeitschritten = zeitschritte_wartend = Counter_bereit
    """
    
    def __init__(self, jahresgesamtverbrauch_kWh):
        
        self.jahresverbrauch = jahresgesamtverbrauch_kWh
        self.aktueller_zeitpunkt_im_jahr: int # = 0 bei Initialisierung -> 01.01. 00:01; am Ende jedes Zeitschritts += 1
        self.aktueller_zeitpunkt_am_tag: int # = 1 bei Initialisierung -> 01.01. 00:01; am Ende jedes Zeitschritts += 1 [0; 1440]

        # ==== Listen zur Organisation der Verbraucher ====
        self.alle_verbraucher = [] # alle, die aktuell existieren = steuerbare_verbraucher + autonome_verbraucher
        self.steuerbare_verbraucher = [] # nur diese können von EMS gesteuert werden
        self.autonome_verbraucher = [] # sind nicht steuerbar, werden von Haushaltsbewohnern aktiviert/deaktiviert
        self.verbraucher_aktiv = [] # Verbraucher, die aktuell laufen/eingeschaltet sind
        self.verbraucher_inaktiv_bereit = [] # laufen aktuell nicht, sollen/können aber gestartet werden
        self.verbraucher_inaktiv_geblockt = [] # können/dürfen nicht gestartet werden
        # ==== ==== ==== ====

        self.BELEUCHTUNG_STUNDEN_PRO_JAHR = 2110
        # Leistungsaufnahme pro Zeitschritt: (self.jahresverbrauch * 0.13)/(BELEUCHTUNG_STUNDEN_PRO_JAHR * STUNDE)
        # := 0.003593997 kW pro Minute


    # ============= START HILFSFUNKTIONEN ===================
    def entferne_verbraucher(self, verbraucher):
        """Entfernt den Verbraucher aus allen relevanten Listen, falls vorhanden."""
        listen = [
            self.alle_verbraucher,
            self.steuerbare_verbraucher,
            self.autonome_verbraucher,
            self.verbraucher_aktiv,
            self.verbraucher_inaktiv_bereit,
            self.verbraucher_inaktiv_geblockt,
        ]
        for liste in listen:
            if verbraucher in liste:
                liste.remove(verbraucher)


    def monatswechsel_beleuchtung(self, beleuchtung, laufzeit, nicht_nutzbar, wartend):
    # Werte setzen
        beleuchtung.laufzeit = laufzeit
        beleuchtung.zeitschritte_nicht_nutzbar = nicht_nutzbar
        beleuchtung.zeitschritte_wartend = wartend
        beleuchtung.cnt_restlaufzeit = laufzeit
        beleuchtung.cnt_geblockt = nicht_nutzbar
        beleuchtung.cnt_bereit = wartend
        beleuchtung.flag_status_aktiv = False # initial sollte Verbraucher "bereit sein -> aktiv == False, geblockt == False"
        beleuchtung.flag_status_geblockt = False
        beleuchtung.flag_status_bereit = True

        # Aus alten Listen entfernen
        self.entferne_verbraucher(beleuchtung)

        # Sicheres Hinzufügen (nur wenn noch nicht enthalten)
        for liste in [
            self.alle_verbraucher,
            self.autonome_verbraucher,
            self.verbraucher_inaktiv_bereit,
        ]:
            if beleuchtung not in liste:
                liste.append(beleuchtung)

    
    # ============= ENDE HILFSFUNKTIONEN ===================

    def initialisiere_haushalt(self):
        """
        Alle Verbraucher des Haushalts instanziieren  
        und initial den Listen 
        self.alle_verbraucher und self.steuerbare_verbraucher bzw. self.autonome_verbraucher
        zuordnen.\n
        'Uhr' self.aktueller_zeitpunkt_im_jahr mit 0 initialisieren (= 01.01. 00:01)
        """
        self.aktueller_zeitpunkt_im_jahr = 0
        self.aktueller_zeitpunkt_am_tag = 1 # normalerweise Start bei 0, aber hier 1, weil Simulation am 01.01. um 00:01 startet


        # Kühl- und Gefriergeräte: 11% des Gesamtjahresverbrauchs
        # laufen täglich 24 Stunden ohne Pause = JAHR
        # ist NICHT ansteuerbar durch EMS
        self.kuehl_und_gefriergeraete = verbraucher.Verbraucher( name='kuehl_und_gefriergeraete',
            laufzeit_in_zeitschritten=1*JAHR, ruhezeitdauer_1_in_zeitschritten=0, ruhezeitdauer_2_in_zeitschritten=0,
            leistungsaufnahme_kW_pro_zeitschritt=self.jahresverbrauch*0.11/JAHR, flag_ist_ansteuerbar=False)
        # self.kuehl_und_gefriergeraete.einschalten()
        
        self.alle_verbraucher.append(self.kuehl_und_gefriergeraete)
        self.autonome_verbraucher.append(self.kuehl_und_gefriergeraete)
        self.verbraucher_inaktiv_bereit.append(self.kuehl_und_gefriergeraete)

# -------------------------------------------

        # Sockelverbraucher: 17% des Gesamtjahresverbrauchs
        # laufen täglich 24 Stunden ohne Pause 
        # ist NICHT ansteuerbar durch EMS
        # ANMERKUNG: läuft von OKTOBER - MÄRZ bzw. JAN - MÄRZ & OKT - DEZ (= 0,5*JAHR)
        # --> Laufzeit = 0,25 * JAHR (auch wenn Jan-März 31+28+31 Tage != Okt-Dez 31+30+31 Tage)
        # ANMERKUNG: math.floor() bzw. math.ceil() verwenden, damit keine Nachkommastellen die Counter zerstören
        # und Anzahl der Zeitschritte pro Jahr passt!
        self.sockelverbraucher = verbraucher.Verbraucher( name='sockelverbraucher',
            laufzeit_in_zeitschritten=math.floor(0.25*JAHR), ruhezeitdauer_1_in_zeitschritten=math.ceil(0.5*JAHR), ruhezeitdauer_2_in_zeitschritten=0,
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.17)/(JAHR/2), flag_ist_ansteuerbar=False)
        
        self.alle_verbraucher.append(self.sockelverbraucher)
        self.autonome_verbraucher.append(self.sockelverbraucher)
        self.verbraucher_inaktiv_bereit.append(self.sockelverbraucher)

# -------------------------------------------

        # Spülmaschine: 8% des Gesamtjahresverbrauchs
        # läuft alle 1 (min) bis 2 (max) Tage jew. durchschnittlich 2,5 Stunden: 2.5 * STUNDE
        # --> geblockt für 1 Tag, danach bereit für 1 Tag (:= läuft alle 1 - 2 Tage)
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # IST ansteuerbar durch EMS

        # Nur aktivieren für EMS OHNE Verbraucher-Scheduling:
        self.spuelmaschine = verbraucher.Verbraucher( name='spuelmaschine',
            laufzeit_in_zeitschritten=int(2.5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(1*TAG-2.5*STUNDE), ruhezeitdauer_2_in_zeitschritten=0,
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.08)/((JAHR/TAG)*STUNDE*2.5), flag_ist_ansteuerbar=True)
        '''
        # Nur aktivieren für EMS MIT Verbraucher-Scheduling:
        self.spuelmaschine = verbraucher.Verbraucher( name='spuelmaschine',
            laufzeit_in_zeitschritten=int(2.5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(1*TAG), ruhezeitdauer_2_in_zeitschritten=int(2*TAG),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.08)/((JAHR/TAG)*STUNDE*2.5), flag_ist_ansteuerbar=True)
        '''
        
        self.alle_verbraucher.append(self.spuelmaschine)
        self.steuerbare_verbraucher.append(self.spuelmaschine)
        self.verbraucher_inaktiv_bereit.append(self.spuelmaschine)

# -------------------------------------------

        # Unterhaltungselektronik: 28% des Gesamtjahresverbrauchs
        # läuft immer von 18:00 - 23:00 Uhr := 5.0 * STUNDE
        # geblockt von 23:00 - 24:00 Uhr := 1,0 * STUNDE
        # bereit von 00:00 - 18:00 Uhr := 18,0 * STUNDE
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # ist NICHT ansteuerbar durch EMS
        self.unterhaltungselektronik = verbraucher.Verbraucher( name='unterhaltungselektronik',
            laufzeit_in_zeitschritten=int(5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(1*STUNDE), ruhezeitdauer_2_in_zeitschritten=int(18*STUNDE),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.28)/((JAHR/TAG)*STUNDE*5.0), flag_ist_ansteuerbar=False)
        
        self.alle_verbraucher.append(self.unterhaltungselektronik)
        self.autonome_verbraucher.append(self.unterhaltungselektronik)
        self.verbraucher_inaktiv_bereit.append(self.unterhaltungselektronik)

# -------------------------------------------

        # Waschmaschine & Trockner: 14% des Gesamtjahresverbrauchs
        # läuft alle 2 (min) bis 3 (max) Tage jew. durchschnittlich 5,0 Stunden: 5.0 * STUNDE
        # --> geblockt für 2 Tage, danach bereit für 1 Tag (:= läuft alle 2 - 3 Tage)
        # Annahme hier ist, dass Waschmaschine und Trockner immer direkt hintereinander jew. 2,5 Std. laufen 
        # und die gleiche Leistungsaufnahme haben. Daher durchschnittlich 5,0 Stunden
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # IST ansteuerbar durch EMS

        # Nur aktivieren für EMS OHNE Verbraucher-Scheduling:
        self.waschen_trocknen = verbraucher.Verbraucher( name='waschen_trocknen',
            laufzeit_in_zeitschritten=int(5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(0.5*WOCHE-5*STUNDE), ruhezeitdauer_2_in_zeitschritten=0,
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.14)/((JAHR/WOCHE)*2*STUNDE*5.0), flag_ist_ansteuerbar=True)
        '''
        # Nur aktivieren für EMS MIT Verbraucher-Scheduling:
        self.waschen_trocknen = verbraucher.Verbraucher( name='waschen_trocknen',
            laufzeit_in_zeitschritten=int(5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(2*TAG), ruhezeitdauer_2_in_zeitschritten=int(1*TAG),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.14)/((JAHR/WOCHE)*2*STUNDE*5.0), flag_ist_ansteuerbar=True)
        '''
        
        self.alle_verbraucher.append(self.waschen_trocknen)
        self.steuerbare_verbraucher.append(self.waschen_trocknen)
        self.verbraucher_inaktiv_bereit.append(self.waschen_trocknen)

# -------------------------------------------

        # Kochen: 9% des Gesamtjahresverbrauchs
        # läuft immer von 19:00 - 20:00 Uhr := 1.0 * STUNDE
        # geblockt von 20:00 - 24:00 Uhr := 4,0 * STUNDE
        # bereit von 00:00 - 19:00 Uhr := 19,0 * STUNDE
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # ist NICHT ansteuerbar durch EMS
        self.kochen = verbraucher.Verbraucher( name='kochen',
            laufzeit_in_zeitschritten=int(1*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(4*STUNDE), ruhezeitdauer_2_in_zeitschritten=int(19*STUNDE),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch*0.09)/((JAHR/TAG)*STUNDE*1.0), flag_ist_ansteuerbar=False)
        
        self.alle_verbraucher.append(self.kochen)
        self.autonome_verbraucher.append(self.kochen)
        self.verbraucher_inaktiv_bereit.append(self.kochen)
        
# -------------------------------------------

        ''' --- E-Auto raus START ---
        ''' # --- E-Auto raus ENDE ---
   
        # Elektroauto: zusätzlicher Verbrauch zum Gesamtjahresverbrauch 
        # -> VW ID 7 Pro mit 77kWh-Batterie
        # Extremfall: lädt 7 Stunden an 11kW-Wallbox (täglich zwischen 18:00 und 6:00 Uhr):= 7.0 * STUNDE
        
        # in der Realität werden pro Tag aber nur ca. 10 - 20 kWh verfahren, 
        # je nach jährlicher Fahrleistung (z. B. 15 Tsd - 30 Tsd km)
        # => Annahme: 1 Std. Ladezeit für 11kWh (ca. 50km/Tag) bzw. 2 Std. für 22 kWh (ca. 100km/Tag)
        # lädt 1 Std. wenn zuhause (zwischen 18:00 und 6:00 Uhr) := 1,0 * STUNDE
        # geblockt immer von 6:00 - 18:00 Uhr (weil nicht zuhause) := 12,0 * STUNDE
        # bereit zwischen 18:00 und 6:00 Uhr, wenn zuhause, abzgl. Ladezeit, also maximal 11 Std := 11,0 * STUNDE
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # IST ansteuerbar durch EMS
         
        self.elektroauto = verbraucher.Verbraucher( name='elektroauto',
            laufzeit_in_zeitschritten=int(1*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(18*STUNDE), ruhezeitdauer_2_in_zeitschritten=int(5*STUNDE),
            leistungsaufnahme_kW_pro_zeitschritt=11.0/60, flag_ist_ansteuerbar=True, flag_hat_batterie=True)

        self.alle_verbraucher.append(self.elektroauto)
        self.steuerbare_verbraucher.append(self.elektroauto)
        self.verbraucher_inaktiv_bereit.append(self.elektroauto)

# -------------------------------------------

# ========== MODELLIERUNG FÜR BELEUCHTUNG ============
        # von 00:00 bis Start := bereit_counter
        # laufzeit ist klar
        # von Endzeit bis 23:59 := block_counter
        # ====================================================
        # START mit Beleuchtung Januar vormittags und Beleuchtung Januar abends
        # Dann in aktualisiere_haushalt() zum Monatswechsel anpassen
        # ANMERKUNG: verwende int() für Zeiten-Argumente, damit Counter Ganzzahlen sind!
        # ====================================================
        # Beleuchtung Januar vormittags
        # läuft immer 6:00 - 8:30 Uhr --> laufzeit = 2.5 * STUNDE
        # geblockt von 8:30 Uhr - 24:00 Uhr --> 15,5 * STUNDE
        # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
        # ist NICHT ansteuerbar durch EMS
        self.beleuchtung_vormittags = verbraucher.Verbraucher( name='beleuchtung_vormittags',
            laufzeit_in_zeitschritten=int(2.5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(15.5*STUNDE), ruhezeitdauer_2_in_zeitschritten=int(6*STUNDE),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch * 0.13)/(self.BELEUCHTUNG_STUNDEN_PRO_JAHR * STUNDE), flag_ist_ansteuerbar=False)
        
        self.alle_verbraucher.append(self.beleuchtung_vormittags)
        self.autonome_verbraucher.append(self.beleuchtung_vormittags)
        self.verbraucher_inaktiv_bereit.append(self.beleuchtung_vormittags)
        
        # ====================================================
        # Beleuchtung Januar abends
        # läuft immer 16:30 - 23:00 Uhr --> laufzeit = 6.5 * STUNDE
        # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
        # bereit von 00:00 - 16:30 Uhr --> 16,5 * STUNDE
        # ist NICHT ansteuerbar durch EMS
        self.beleuchtung_abends = verbraucher.Verbraucher( name='beleuchtung_abends',
            laufzeit_in_zeitschritten=int(6.5*STUNDE), ruhezeitdauer_1_in_zeitschritten=int(1*STUNDE), ruhezeitdauer_2_in_zeitschritten=int(16.5*STUNDE),
            leistungsaufnahme_kW_pro_zeitschritt=(self.jahresverbrauch * 0.13)/(self.BELEUCHTUNG_STUNDEN_PRO_JAHR * STUNDE), flag_ist_ansteuerbar=False)
        
        self.alle_verbraucher.append(self.beleuchtung_abends)
        self.autonome_verbraucher.append(self.beleuchtung_abends)
        self.verbraucher_inaktiv_bereit.append(self.beleuchtung_abends)


    def aktualisiere_haushalt(self, aktueller_zeitschritt : int):
        """
        Alle Verbraucher des Haushalts werden anhand ihrer aktuellen Counter-Stände
        den jew. Aktivitäts-Listen Listen zugeordnet bzw. daraus entfernt:\n
        self.verbraucher_aktiv, self.verbraucher_inaktiv_bereit, self.verbraucher_inaktiv_geblockt\n
        - wenn verbraucher.cnt_bereit == 0, dann einschalten() & self.verbraucher_inaktiv_bereit -> self.verbraucher_aktiv
        - wenn verbraucher.cnt_restlaufzeit == 0, dann ausschalten() & self.verbraucher_aktiv -> self.verbraucher_inaktiv_geblockt
        - wenn verbraucher.cnt_geblockt == 0, dann self.verbraucher_inaktiv_geblockt -> self.verbraucher_inaktiv_bereit

        :param aktueller_zeitschritt: aktueller Zeitschritt der Simulation

        ACHTUNG: Es wird stets zuerst für alle Verbraucher verbraucher.aktualisiere_verbraucher()
        ausgeführt, damit die Flags aller Verbraucher aktuell sind!\n

        """

        self.aktueller_zeitpunkt_im_jahr = aktueller_zeitschritt
        
        for verbraucher in self.alle_verbraucher:
            verbraucher.aktualisiere_counter()
        
        # Verwaltung der Listen self.alle_verbraucher und self.steuerbare_verbraucher
        # bzw. self.autonome_verbraucher nach aktuellem Zeitpunkt
        # für jahreszeit- bzw. monatsabhängige Verbraucher:

              
        match self.aktueller_zeitpunkt_im_jahr:
            case Monat.JANUAR_01:
                pass

            case Monat.FEBRUAR_01:
                # Beleuchtung Februar vormittags
                # läuft immer 6:00 - 8:00 Uhr --> laufzeit = 2,0 * STUNDE
                # geblockt von 8:00 Uhr - 24:00 Uhr --> 16,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(2*STUNDE), int(16*STUNDE), int(6*STUNDE))

                # Beleuchtung Februar abends
                # läuft immer 17:00 - 23:00 Uhr --> laufzeit = 6,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 17:00 Uhr --> 17,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(6*STUNDE), int(1*STUNDE), int(17*STUNDE))

            case Monat.MAERZ_01:

                # Beleuchtung März vormittags
                # läuft immer 6:00 - 7:00 Uhr --> laufzeit = 1,0 * STUNDE
                # geblockt von 7:00 Uhr - 24:00 Uhr --> 17,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(1*STUNDE), int(17*STUNDE), int(6*STUNDE))

                # Beleuchtung März abends
                # läuft immer 18:00 - 23:00 Uhr --> laufzeit = 5,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 18:00 Uhr --> 18,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(5*STUNDE), int(1*STUNDE), int(18*STUNDE))

            case Monat.APRIL_01:
                # Beleuchtung April vormittags
                # läuft immer 6:00 - 7:00 Uhr --> laufzeit = 1,0 * STUNDE
                # geblockt von 7:00 Uhr - 24:00 Uhr --> 17,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(1*STUNDE), int(17*STUNDE), int(6*STUNDE))

                # Beleuchtung April abends
                # läuft immer 19:30 - 23:00 Uhr --> laufzeit = 3,5 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 19:30 Uhr --> 19,5 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(3.5*STUNDE), int(1*STUNDE), int(19.5*STUNDE))
                
            case Monat.MAI_01:
                # Beleuchtung Mai vormittags --> keine Beleuchtung vormittags
                # --> laufzeit = 0,0 * STUNDE
                # geblockt von 00:00 Uhr - 24:00 Uhr --> 1 * TAG
                # bereit = 0,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, 0, int(1*TAG), 0)

                # Beleuchtung Mai abends
                # läuft immer 20:00 - 23:00 Uhr --> laufzeit = 3,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 20:00 Uhr --> 20,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(3*STUNDE), int(1*STUNDE), int(20*STUNDE))

            case Monat.JUNI_01:
                # Beleuchtung Juni vormittags --> keine Beleuchtung vormittags
                # --> laufzeit = 0,0 * STUNDE
                # geblockt von 00:00 Uhr - 24:00 Uhr --> 1 * TAG
                # bereit = 0,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, 0, int(1*TAG), 0)

                # Beleuchtung Juni abends
                # läuft immer 20:30 - 23:00 Uhr --> laufzeit = 2,5 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 20:30 Uhr --> 20,5 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(2.5*STUNDE), int(1*STUNDE), int(20.5*STUNDE))
                
            case Monat.JULI_01:
                # Beleuchtung Juli vormittags --> keine Beleuchtung vormittags
                # --> laufzeit = 0,0 * STUNDE
                # geblockt von 00:00 Uhr - 24:00 Uhr --> 1 * TAG
                # bereit = 0,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, 0, int(1*TAG), 0)

                # Beleuchtung Juli abends
                # läuft immer 20:30 - 23:00 Uhr --> laufzeit = 2,5 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 20:30 Uhr --> 20,5 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(2.5*STUNDE), int(1*STUNDE), int(20.5*STUNDE))
                
            case Monat.AUGUST_01:
                # Beleuchtung August vormittags 
                # läuft immer 6:00 - 6:30 Uhr --> laufzeit = 0,5 * STUNDE
                # geblockt von 6:30 Uhr - 24:00 Uhr --> 17,5 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(0.5*STUNDE), int(17.5*STUNDE), int(6*STUNDE))

                # Beleuchtung August abends
                # läuft immer 20:00 - 23:00 Uhr --> laufzeit = 3,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 20:00 Uhr --> 20,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(3*STUNDE), int(1*STUNDE), int(20*STUNDE))
                
            case Monat.SEPTEMBER_01:
                # Beleuchtung September vormittags 
                # läuft immer 6:00 - 7:00 Uhr --> laufzeit = 1,0 * STUNDE
                # geblockt von 7:00 Uhr - 24:00 Uhr --> 17,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(1*STUNDE), int(17*STUNDE), int(6*STUNDE))

                # Beleuchtung September abends
                # läuft immer 19:00 - 23:00 Uhr --> laufzeit = 4,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 19:00 Uhr --> 19,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(4*STUNDE), int(1*STUNDE), int(19*STUNDE))
                
            case Monat.OKTOBER_01:
                # Beleuchtung Oktober vormittags 
                # läuft immer 6:00 - 8:00 Uhr --> laufzeit = 2,0 * STUNDE
                # geblockt von 8:00 Uhr - 24:00 Uhr --> 16,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(2*STUNDE), int(16*STUNDE), int(6*STUNDE))

                # Beleuchtung Oktober abends
                # läuft immer 18:00 - 23:00 Uhr --> laufzeit = 5,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 18:00 Uhr --> 18,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(5*STUNDE), int(1*STUNDE), int(18*STUNDE))

            case Monat.NOVEMBER_01:
                # Beleuchtung November vormittags 
                # läuft immer 6:00 - 8:00 Uhr --> laufzeit = 2,0 * STUNDE
                # geblockt von 8:00 Uhr - 24:00 Uhr --> 16,0 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(2*STUNDE), int(16*STUNDE), int(6*STUNDE))

                # Beleuchtung November abends
                # läuft immer 16:00 - 23:00 Uhr --> laufzeit = 7,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 16:00 Uhr --> 16,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(7*STUNDE), int(1*STUNDE), int(16*STUNDE))
                
            case Monat.DEZEMBER_01:
                # Beleuchtung Dezember vormittags 
                # läuft immer 6:00 - 8:30 Uhr --> laufzeit = 2,5 * STUNDE
                # geblockt von 8:30 Uhr - 24:00 Uhr --> 15,5 * STUNDE
                # bereit von 00:00 - 6:00 Uhr --> 6,0 * STUNDE
                # ist NICHT ansteuerbar durch EMS
                self.monatswechsel_beleuchtung(self.beleuchtung_vormittags, int(2.5*STUNDE), int(15.5*STUNDE), int(6*STUNDE))

                # Beleuchtung Dezember abends
                # läuft immer 16:00 - 23:00 Uhr --> laufzeit = 7,0 * STUNDE
                # geblockt von 23:00 Uhr - 24:00 Uhr --> 1,0 * STUNDE
                # bereit von 00:00 - 16:00 Uhr --> 16,0 * STUNDE
                self.monatswechsel_beleuchtung(self.beleuchtung_abends, int(7*STUNDE), int(1*STUNDE), int(16*STUNDE))
                
            case _:
                pass
          
        
# ======= LISTEN AKTUALISIEREN =======
# ALLE Verbraucher gehen immer von aktiv -> bereit -> geblockt -> aktiv

        # für ALLE aktiven Verbraucher, weil sie stets durchlaufen und dann abschalten:
        for verbraucher in self.verbraucher_aktiv:
            if verbraucher.cnt_restlaufzeit == 0:
                verbraucher.ausschalten()
                self.verbraucher_aktiv.remove(verbraucher)
                self.verbraucher_inaktiv_geblockt.append(verbraucher)
  
        for verbraucher in self.verbraucher_inaktiv_geblockt:
            
        # ALLE Verbraucher gehen immer von aktiv -> bereit -> geblockt -> aktiv
            # Direktes Starten von geblockten nur für Autonome Verbraucher:
            if verbraucher.cnt_geblockt == 0:
                verbraucher.setze_in_bereitschaft()
                self.verbraucher_inaktiv_geblockt.remove(verbraucher)
                self.verbraucher_inaktiv_bereit.append(verbraucher)
            
        for verbraucher in self.verbraucher_inaktiv_bereit:
            if verbraucher.cnt_bereit == 0 or verbraucher.flag_jetzt_einschalten == True:
                self.verbraucher_inaktiv_bereit.remove(verbraucher)
                self.verbraucher_aktiv.append(verbraucher)
                verbraucher.einschalten()
                # ERKLÄRUNG Bereitschaftscounter für Verbraucher:
                # - autonome Verbraucher werden automatisch gestartet, wenn "bereit"-counter abgelaufen
                # - für EMS-steuerbare Verbraucher entspricht das dem "Notstart", damit spätmöglichst starten
            

# TODO: fragwürdig, ob interne Uhe noch nötig?
# ======= "Uhr" FÜR DEN TAG des Haushalts aktualisieren =======
        # if self.aktueller_zeitpunkt_im_jahr
        # self.aktueller_zeitpunkt_im_jahr += 1
        if self.aktueller_zeitpunkt_am_tag == 1440:
            self.aktueller_zeitpunkt_am_tag = 0 # reset = neuer Tag
        else:
            self.aktueller_zeitpunkt_am_tag += 1 # sonst 1 Zeitschritt weiter

        # self.aktueller_zeitpunkt_im_jahr += 1


    def get_gesamtverbrauch_pro_zeitschritt(self) -> float:
        """
        Für alle aktuell aktiven Verbraucher (in self.verbraucher_aktiv)
        wird der jeweilige Verbrauch des Zeitschritts mittels 
        verbraucher.get_verbrauch_pro_zeitschritt() zu 
        gesamtverbrauch_pro_zeitschrittaufsummiert.

        :return gesamtverbrauch_pro_zeitschritt: Summe aller aktiven Verbraucher

        Geht auch an Messeinrichtung --> Kennzahlen
        """

        gesamtverbrauch_pro_zeitschritt = 0.0
        
        for verbraucher in self.verbraucher_aktiv:
            gesamtverbrauch_pro_zeitschritt += verbraucher.get_verbrauch_pro_zeitschritt()
        
        return gesamtverbrauch_pro_zeitschritt


    def get_einschaltbare_verbraucher(self):
        einschaltbare_verbraucher = []
        for verbraucher in self.verbraucher_inaktiv_bereit:
            if verbraucher.flag_ist_steuerbar:
                einschaltbare_verbraucher.append(verbraucher)

        return einschaltbare_verbraucher
