# Energiemanagementsystem des Haushalts, das alle Komponenten koordiniert
"""
Energiemanagementsystem (EMS) zum Verwalten von Energieüberschuss 
(Einspeisen ins Netz oder Laden in Energiespeicher) und Energiedefizit 
(Beziehen aus Netz oder Entladen aus Energiespeicher).

Hier kann eine ML/RL-Anbindung über Liste zulässiger Aktionen (actions[])
und Beobachtungen des Gesamtsytems (observations{}) erfolgen.

"""
import numpy as np
import pandas as pd

import energiespeicher
import haushalt
import konstanten
import messeinrichtung
import netzanschluss
import pv_anlage
import verbraucher

class EnergieManagementSystem:
    """
    Args:
        ems_typ (int): 
            - 0 (BASELINE) --> Speicher immer laden, sobald möglich OHNE Verbraucher-Scheduling, 
            - 1 --> Speicher ab Mittag laden OHNE Verbraucher-Scheduling
            - 2 --> Speicher immer laden, sobald möglich MIT Verbraucher-Scheduling
            - 3 --> Speicher ab Mittag laden MIT Verbraucher-Scheduling

    Attributes:
        tagescounter (int): zur tageszeitabhängigen Steuerung von Aktionen

    """

    def __init__(self, energiespeicher: object, haushalt: object, netzanschluss: object, ems_typ: int):
  
        self.energiespeicher = energiespeicher
        self.netzanschluss = netzanschluss
        self.haushalt = haushalt
        self.strompreise_jahr_gesamt = netzanschluss.get_jahresliste_strompreise()

        self.platzhalter_ids_einschaltbare_verbraucher = None
        self.startzeitpunkte_verbraucher = {}

        if ems_typ < 1:
            self.ems_typ = 0
# !!!
# !!! für Implementierung von RL-Agenten in den folgenden zwei Zeilen 3 ersetzen durch 4 !!!
# !!!
        elif ems_typ > 3:
            self.ems_typ = 3
        else:
            self.ems_typ = ems_typ

        # 0 --> Speicher immer laden, sobald möglich OHNE Verbraucher-Scheduling (= BASELINE) 
        # 1 --> Speicher ab Mittag laden OHNE Verbraucher-Scheduling
        # 2 --> Speicher immer laden, sobald möglich MIT Verbraucher-Scheduling
        # 3 --> Speicher ab Mittag laden MIT Verbraucher-Scheduling
        # 4 -> RL-Agent (Möglichkeit vorgesehen)


    def _bestimme_guenstigsten_startindex_fuer_verbraucher(self, index_jahrescounter: int, rest_counter_bereit: int, laufzeit: int):
        """
        Gibt den Index für die Zeitserie der Simulation zurück, bei dessen 
        Start ein Verbraucher für seine verbleibende Bereitschaftszeit (Counter)
        zum niedrigsten Durchschnittsstrompreis laufen würde.
        """
        liste_strompreise_jahr = self.strompreise_jahr_gesamt
        startpunkt = None

        relevanter_bereich = liste_strompreise_jahr[index_jahrescounter : index_jahrescounter+rest_counter_bereit]
    
        # Liste in Pandas-Series umwandeln für effizientere Suche des Startpunkts:
       
        serie_relevanter_bereich = pd.Series(relevanter_bereich)
        k = laufzeit
        
        # Absicherung, falls Laufzeit > Wartezeit:
        if len(relevanter_bereich) < k or len(relevanter_bereich) == 0:
            return index_jahrescounter  

        # neue pandas-Series mit Durchschnitt der letzten k Werte (Gleitender Mittelwert) an Index k-1
        roll_avgs = serie_relevanter_bereich.rolling(window=k).mean()

        # Ersetze mögliche NaN-Werte in roll_avgs aufgrund noch nicht vollständigem Sliding-Window:
        roll_avgs_filled = roll_avgs.fillna(10000)

        # Index des kleinsten Werts in roll_avgs (erstes gültiges Fenster beginnt bei k-1)
        pos_min = np.argmin(roll_avgs_filled.to_numpy())
        min_index = roll_avgs_filled.index[pos_min] - (k - 1)

        # Der tatsächliche Startindex in der Liste (1, falls durch -(k-1) Index negativ würde):
        startpunkt= min_index if min_index >= 1 else 1

        # Der minimale Durchschnittswert
        min_avg = roll_avgs.min()

        print(f"Startindex: {startpunkt + index_jahrescounter} mit minimalem Durchschnitt: {min_avg}")

        return startpunkt + index_jahrescounter
        

    def walte_deines_amtes(self, observations: dict):
        """
        Args:
            observations (dict): Zustandsvektor der Umgebung
            actions (list): Liste möglicher Aktionen

        Attributes:
            MITTAGSZEIT: setzen, um die Aktivierung der Speicherladung anzupassen
        """

        # ==== Observations ====
        energiebilanz = observations[konstanten.ENERGIEBILANZ_AKTUELL_KWH]
        jahrescounter_index = observations[konstanten.ZEITSCHRITT_AKTUELL]
        strompreis = observations[konstanten.STROMPREIS_AKTUELL_EUR_MWH]
        einspeiseverguetung  = observations[konstanten.EINSPEISEVERGUETUNG_AKTUELL_CT_KWH]
        einschaltbare_verbraucher = observations[konstanten.EINSCHALTBARE_VERBRAUCHER]
        strompreise_jahr_gesamt = self.strompreise_jahr_gesamt # Liste mit Strompreisen für gesamtes Jahr
        # ==== ==== ==== ====

        # ==== Actions ====
        actions = [
            lambda: self.energiespeicher.lade(abs(energiebilanz)),
            lambda: self.energiespeicher.entlade(abs(energiebilanz)),
            lambda: self.netzanschluss.speise_ins_netz(rest_kWh, einspeiseverguetung),
            lambda: self.netzanschluss.beziehe_aus_netz(rest_kWh),
            lambda: setattr(verbraucher, 'flag_jetzt_einschalten', True),
        ]
# in lesbarerer Form für EMS_0 bis EMS_3        
        action_lade_energiespeicher = actions[0]
        action_entlade_energiespeicher = actions[1]
        action_speise_ins_netz = actions[2]
        action_beziehe_aus_netz = actions[3]
        action_starte_verbraucher = actions[4]
        # ==== ==== ==== ====

        tagescounter = 1 + jahrescounter_index % 1440 # Tageslänge = 1440 Zeitschritte
        MITTAGSZEIT = 60 * 11 # 11:00 Uhr starten des Speicherladens; Minuten bis dahin --> 60 *

        return_nachricht = ""

        # ================= Prüfausgaben Listenzuordnung & -aktualisierung =================
        '''
        print(f"Einschaltbare Verbraucher: {einschaltbare_verbraucher}")
        print(f"Aktive Verbraucher: {self.haushalt.verbraucher_aktiv}")
        print(f"Inaktive Verbraucher Bereit: {self.haushalt.verbraucher_inaktiv_bereit}")
        print(f"Inaktive Verbraucher Geblockt: {self.haushalt.verbraucher_inaktiv_geblockt}")
        '''
        # ================= ---------------------- =================


        if self.ems_typ == 0:
            # wenn < 0 --> mehr PV-Ertrag als Verbrauch
            if energiebilanz < 0:
                rest_kWh = action_lade_energiespeicher()
                return_nachricht += f"Nicht speicherbare Energiemenge: {rest_kWh}\n"
                if rest_kWh > 0:
                    action_speise_ins_netz()
                    return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

            # wenn > 0 --> mehr Verbrauch als PV-Ertrag
            elif energiebilanz > 0:
                rest_kWh = action_entlade_energiespeicher()
                return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                if rest_kWh > 0:
                    action_beziehe_aus_netz()
                    return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
            # wenn = 0 --> Verbrauch = PV-Ertrag
            else:
                return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"
        
            print(return_nachricht)


        elif self.ems_typ == 1:
        # Laden des Energiespeichers erst ab der Mittagszeit, bis dahin Ertragsüberschuss direkt ins Netz einspeisen
            if tagescounter < MITTAGSZEIT:
                # wenn < 0 --> mehr PV-Ertrag als Verbrauch
                if energiebilanz < 0:
                    rest_kWh = abs(energiebilanz)
                    action_speise_ins_netz()
                    return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

                # wenn > 0 --> mehr Verbrauch als PV-Ertrag
                elif energiebilanz > 0:
                    rest_kWh = action_entlade_energiespeicher()
                    return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_beziehe_aus_netz()
                        return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
                # wenn = 0 --> Verbrauch = PV-Ertrag
                else:
                    return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"

            elif tagescounter >= MITTAGSZEIT:
                if energiebilanz < 0:
                    rest_kWh = action_lade_energiespeicher()
                    return_nachricht += f"Nicht speicherbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_speise_ins_netz()
                        return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

                # wenn > 0 --> mehr Verbrauch als PV-Ertrag
                elif energiebilanz > 0:
                    rest_kWh = action_entlade_energiespeicher()
                    return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_beziehe_aus_netz()
                        return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
                # wenn = 0 --> Verbrauch = PV-Ertrag
                else:
                    return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"
        
            print(return_nachricht)
            

        elif self.ems_typ == 2:
        

        ############ Ansteuerung steuerbarer Verbraucher ############
            alte_ids = self.platzhalter_ids_einschaltbare_verbraucher
            neue_ids = [id(v) for v in einschaltbare_verbraucher]
            print(alte_ids)
            print(neue_ids)

            if alte_ids != neue_ids:
            # Bestimme Index für günstigsten Verbrauch nur, wenn sich Liste der einschaltbaren Verbraucher geändert hat:
                
                # DEBUG: 
                print("Die Listen unterscheiden sich (Reihenfolge oder Inhalte)")
                self.startzeitpunkte_verbraucher.clear()
                self.platzhalter_ids_einschaltbare_verbraucher = neue_ids

                for verbraucher in einschaltbare_verbraucher:

                    restzeit_bereit = verbraucher.cnt_bereit
                    laufzeit = verbraucher.laufzeit                
                    startindex = self._bestimme_guenstigsten_startindex_fuer_verbraucher(jahrescounter_index, restzeit_bereit, laufzeit)

                    self.startzeitpunkte_verbraucher[id(verbraucher)] = startindex
                
            for verbraucher in einschaltbare_verbraucher:
                startindex = self.startzeitpunkte_verbraucher[id(verbraucher)]
                
                if jahrescounter_index == startindex:
                    print(f"Für {verbraucher} bestimmter Startindex: JETZT")
                    action_starte_verbraucher
                else:
                    print(f"Für {verbraucher} bestimmter Startindex: {startindex}")

            ############ -------------------------------- ############

            ############ Speicher- & Stromnetz-Management ############

            if energiebilanz < 0:
                rest_kWh = action_lade_energiespeicher()
                return_nachricht += f"Nicht speicherbare Energiemenge: {rest_kWh}\n"
                if rest_kWh > 0:
                    action_speise_ins_netz()
                    return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

            # wenn > 0 --> mehr Verbrauch als PV-Ertrag
            elif energiebilanz > 0:
                rest_kWh = action_entlade_energiespeicher()
                return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                if rest_kWh > 0:
                    action_beziehe_aus_netz()
                    return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
            # wenn = 0 --> Verbrauch = PV-Ertrag
            else:
                return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"
        
            print(return_nachricht)

        ############ -------------------------------- ############


        elif self.ems_typ == 3:
        ############ Ansteuerung steuerbarer Verbraucher ############
            alte_ids = self.platzhalter_ids_einschaltbare_verbraucher
            neue_ids = [id(v) for v in einschaltbare_verbraucher]
            print(alte_ids)
            print(neue_ids)

            if alte_ids != neue_ids:
            # Bestimme Index für günstigsten Verbrauch nur, wenn sich Liste der einschaltbaren Verbraucher geändert hat:
                
                # ========= Infos zum Debuggen: ========= 
                print("Die Listen unterscheiden sich (Reihenfolge oder Inhalte)")
                self.startzeitpunkte_verbraucher.clear()
                self.platzhalter_ids_einschaltbare_verbraucher = neue_ids
                # ========= ========= =========

                for verbraucher in einschaltbare_verbraucher:

                    restzeit_bereit = verbraucher.cnt_bereit
                    laufzeit = verbraucher.laufzeit                
                    startindex = self._bestimme_guenstigsten_startindex_fuer_verbraucher(jahrescounter_index, restzeit_bereit, laufzeit)

                    self.startzeitpunkte_verbraucher[id(verbraucher)] = startindex
                
            for verbraucher in einschaltbare_verbraucher:
                startindex = self.startzeitpunkte_verbraucher[id(verbraucher)]
                
                if jahrescounter_index == startindex:
                    print(f"Für {verbraucher} bestimmter Startindex: JETZT")
                    action_starte_verbraucher
                else:
                    print(f"Für {verbraucher} bestimmter Startindex: {startindex}")

            ############ -------------------------------- ############

            ############ Speicher- & Stromnetz-Management ############

            # Laden des Energiespeichers erst ab der Mittagszeit, bis dahin Ertragsüberschuss direkt ins Netz einspeisen
            if tagescounter < MITTAGSZEIT:
                # wenn < 0 --> mehr PV-Ertrag als Verbrauch
                if energiebilanz < 0:
                    rest_kWh = abs(energiebilanz)
                    action_speise_ins_netz()
                    return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

                # wenn > 0 --> mehr Verbrauch als PV-Ertrag
                elif energiebilanz > 0:
                    rest_kWh = action_entlade_energiespeicher()
                    return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_beziehe_aus_netz()
                        return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
                # wenn = 0 --> Verbrauch = PV-Ertrag
                else:
                    return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"

            elif tagescounter >= MITTAGSZEIT:
                if energiebilanz < 0:
                    rest_kWh = action_lade_energiespeicher()
                    return_nachricht += f"Nicht speicherbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_speise_ins_netz()
                        return_nachricht += f"Ertrag für {rest_kWh} kWh: {rest_kWh * einspeiseverguetung} ct.\n"# Berechne Ertrag = rest_kWh * Einspeisevergütung

                # wenn > 0 --> mehr Verbrauch als PV-Ertrag
                elif energiebilanz > 0:
                    rest_kWh = action_entlade_energiespeicher()
                    return_nachricht += f"Nicht entnehmbare Energiemenge: {rest_kWh}\n"
                    if rest_kWh > 0:
                        action_beziehe_aus_netz()
                        return_nachricht += f"Kosten für {rest_kWh} kWh: {rest_kWh * strompreis/10} ct.\n"# Berechne Stromkosten = rest_kWh * aktueller_Strompreis / 10 (weil EUR/MWh --> ct/kWh)
                # wenn = 0 --> Verbrauch = PV-Ertrag
                else:
                    return_nachricht += "Verbrauch = PV-Ertrag: Keine Interaktion mit Speicher nötig.\n"
        
            print(return_nachricht)

            ############ -------------------------------- ############


# !!! EMS-Typ 4 aktivieren und implementieren für Einbindung von RL-Agenten !!!
        # elif self.ems_typ == 4:
        #     pass
        
        # Es ist darauf zu achten, dass der Agent die Aktion zum Einschalten des Verbrauchers 
        # (actions[4]) nur für einschaltbare Verbraucher durchführen darf.
        # Eine entsprechende Prüfung (z. B. Einbettung in if-Abfrage) ist 
        # über die Observation 
        # einschaltbare_verbraucher = observations[konstanten.EINSCHALTBARE_VERBRAUCHER]
        # möglich.
        # Zur Berechnung einer Belohnungsfunktion (reward) für den Agenten sind
        # als Observation alle möglichen Werte des Zustandsvektors (vgl. Messeinrichtung)
        # wählbar und in dieser Funktion def walte_deines_amtes() zugänglich.
