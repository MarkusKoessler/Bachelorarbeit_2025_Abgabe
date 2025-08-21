"""
Modellierung und Simulation der Verbraucher des Haushalts

"""

import random
import pandas as pd
from datetime import datetime


class Verbraucher:
    """
    Es gibt EMS-ansteuerbare Verbraucher und autonome Verbraucher:
    1) EMS-ansteuerbare Verbraucher sind nur: Spülmaschine, Elektrofahrzeug, Waschmaschine_Trockner
    --> flag_ist_ansteuerbar = True
    --> ansteuerbare Verbraucher benötigen einen "Notstart", zu dem sie spätestens automatisch gestartet werden
    2) Autonome Verbraucher sind alle Verbraucher, die nicht zeitgeplant angesteuert werden sollen/können.
    Sie werden "willkürlich" von den Bewohnern des Haushalts aktiviert/deaktiviert.
    Dies sind: Beleuchtung, InfoTec_TV_Audio, Kuehl_Gefriergeraete, Kochen, Sockelverbrauch
    --> für genauere Informationen und Charakteristika dazu siehe Erläuterungen in der Ausarbeitung
    
    :param laufzeit_in_zeitschritten: Zeitschritte, die der Verbraucher läuft, wenn er eingeschaltet wurde
    :param zeitschritte_nicht_nutzbar: Zeitschritte, die der Verbraucher nicht läuft und nicht gestartet werden kann/darf (i. d. R. = cnt_geblockt)
    :param zeitschritte_wartend: Zeitschritte, die der Verbraucher nicht läuft, aber evtl. gestartet werden kann/darf (je nach Verbraucher-Typ)

    :param leistungsaufnahme_kW_pro_zeitschritt: auf den einzelnen Zeitschritt umgelegte durchschnittliche Leistungsaufnahme
    basierend auf Anteil des Verbrauchers am Jahresgesamtverbrauch des Haushalts und der Gesamtlaufzeit des Verbrauchers pro Jahr 
    :param flag_ist_ansteuerbar: True für EMS-ansteuerbare Verbraucher, False für autonome Verbraucher
    """

    def __init__(self, name: str, laufzeit_in_zeitschritten: int, ruhezeitdauer_1_in_zeitschritten: int, ruhezeitdauer_2_in_zeitschritten: int, leistungsaufnahme_kW_pro_zeitschritt: float, flag_ist_ansteuerbar: bool, flag_hat_batterie=False):
        self.name = name # Namen der Instanz übergeben für Kontrollausgaben in Listen von Haushalt
        self.laufzeit = laufzeit_in_zeitschritten # in Zeitschritten von 1 Minute
        self.verbrauch = leistungsaufnahme_kW_pro_zeitschritt # Annahme, dass über gesamte Laufzeit Gesamtleistungsaufnahme des Programms konstant verteilt
        # -> ist vertretbar, weil wir Programme immer vollständig ablaufen lassen wollen!
        self.zeitschritte_nicht_nutzbar = ruhezeitdauer_1_in_zeitschritten
        self.zeitschritte_wartend = ruhezeitdauer_2_in_zeitschritten
        
        

        
        # ===== Counter für Verwaltung der Typen-Listen in haushalt.py =======
        self.cnt_restlaufzeit: int  = None # = self.laufzeit  initial, wenn gestartet -- pro Zeitschritt
        self.cnt_geblockt: int = None # = 0 wenn von aktiv -> inaktiv, solange Verbraucher nicht wieder gestartet werden kann/darf
        self.cnt_bereit: int = None

        # ===== Flags: insb. für Aktualisierung der Counter-Stände in aktualisiere_counter(self) =======
        self.flag_status_aktiv = False # initial sollte Verbraucher "bereit sein -> aktiv == False, geblockt == False"
        self.flag_status_geblockt = False
        self.flag_status_bereit = True
        self.flag_jetzt_einschalten = False # wenn True, muss eingeschaltet werden (von Haushalt)
        self.flag_ist_steuerbar = flag_ist_ansteuerbar
        self.flag_hat_energiespeicher = flag_hat_batterie


    '''
    # Für vollständiges Debugging aller Parameter eines Verbrauchers:
    def __repr__(self):
            return (f"Verbraucher(Name: {self.name}, Leistungsaufnahme: {self.verbrauch} kW, Gesamtlaufzeit: {self.laufzeit}, Flag_Ansteuerbar: {self.flag_ist_steuerbar}, Flag_Hat_Batterie: {self.flag_hat_energiespeicher}\n"
                    f"Cnt_Restlaufzeit: {self.cnt_restlaufzeit}, Cnt_Geblockt: {self.cnt_geblockt}, Cnt_Bereit: {self.cnt_bereit}, \n"
                    f"Para_Ruhezeit_1: {self.zeitschritte_nicht_nutzbar}, Para_Ruhezeit_2: {self.zeitschritte_wartend}, \n"
                    f"Flag_Aktiv: {self.flag_status_aktiv}, Flag_Geblockt: {self.flag_status_geblockt}, Flag_Bereit: {self.flag_status_bereit}\n")
    '''

    def __repr__(self):
            return (f"Verbraucher(Name: {self.name},Flag_Ansteuerbar: {self.flag_ist_steuerbar}, Gesamtlaufzeit: {self.laufzeit}, \n"
                    f"Cnt_Restlaufzeit: {self.cnt_restlaufzeit}, Cnt_Geblockt: {self.cnt_geblockt}, Cnt_Bereit: {self.cnt_bereit}, \n"
                    f"Flag_Aktiv: {self.flag_status_aktiv}, Flag_Geblockt: {self.flag_status_geblockt}, Flag_Bereit: {self.flag_status_bereit}")
    

    def get_verbrauch_pro_zeitschritt(self) -> float:
        """
        Es wird davon ausgegangen, dass die Verbraucher über die gesamte Laufzeit
        die gesamte Leistungsaufnahme gleichmäßig pro Zeitschritt beziehen
        :return self.verbrauch: Gibt den Verbrauch in kWh für den aktuellen Zeitschritt zurück
        """
        return self.verbrauch

    def aktualisiere_counter(self):
        """
        Muss in der Simulation am Ende jedes Zeitschritts ausgeführt werden,
        damit Zeitaktualisierung und Abgleich mit aktuellem Zeitschritt erfolgt.
        """

        # ====== Aktiv-Counter: ======
        # wenn noch nicht initialisiert, dann initialisieren:
        if self.cnt_restlaufzeit is None:
            self.cnt_restlaufzeit = self.laufzeit

        # sonst dekrementieren, weil ein Zeitschritt weiter
        elif self.cnt_restlaufzeit > 0  and self.flag_status_aktiv:
            self.cnt_restlaufzeit -= 1
        
        # ====== Geblockt-Counter: ======
        # wenn noch nicht initialisiert, dann initialisieren:
        if self.cnt_geblockt == None:
            self.cnt_geblockt = self.zeitschritte_nicht_nutzbar

        # sonst dekrementieren, weil ein Zeitschritt weiter
        elif self.cnt_geblockt > 0 and self.flag_status_geblockt:
            self.cnt_geblockt -= 1

        # ====== Bereit-Counter: ======
        # wenn noch nicht initialisiert, dann initialisieren:
        if self.cnt_bereit == None:
            self.cnt_bereit = self.zeitschritte_wartend 
        # bei steuerbaren Verbrauchern kann es sein, dass der Bereit-Counter 
        # noch nicht abgelaufen ist, wenn der Verbraucher/eingeschaltet wird 
        # siehe einschalten()

        # sonst dekrementieren, weil ein Zeitschritt weiter
        elif self.cnt_bereit > 0 and self.flag_status_bereit:
            self.cnt_bereit -= 1


    def setze_in_bereitschaft(self):
        """
        Entspricht Zustandsübergang "geblockt" -> "bereit"
        """
        self.flag_status_aktiv = False
        self.flag_status_geblockt = False
        self.flag_status_bereit = True
        self.cnt_geblockt = self.zeitschritte_nicht_nutzbar


    def einschalten(self):
        """
        Entspricht Zustandsübergang "bereit" -> "aktiv"
        """
        
        self.flag_status_aktiv = True
        self.flag_status_geblockt = False
        self.flag_status_bereit = False
        self.flag_jetzt_einschalten = False
        
        if not self.flag_hat_energiespeicher:
            self.cnt_bereit = self.zeitschritte_wartend # für nächste "bereit"-Phase re-initialisieren
            self.cnt_geblockt = self.zeitschritte_nicht_nutzbar # für nächste "geblockt"-Phase re-initialisieren
        else: # für Elektroauto
            self.cnt_geblockt = self.zeitschritte_nicht_nutzbar + self.cnt_bereit # FOR REAL für nächste "geblockt"-Phase re-initialisieren
            self.cnt_bereit = self.zeitschritte_wartend # für nächste "bereit"-Phase re-initialisieren
        

    def ausschalten(self):
        """
        Entspricht Zustandsübergang "läuft/aktiv" -> "geblockt"
        Aktuelle Annahme, dass sich nur selbst nach Ablauf des Programms 
        (self.cnt_restlaufzeit == 0) abschalten kann und nicht vom ems abgeschaltet werden kann.
        --> Programme sollen immer durchlaufen.
        siehe dazu Abschnitt in Ausarbeitung: "Praktische Aspekte im Alltag"
        """
        # nur das Aktiv-Flag anpassen!
        # Counter werden nur über akt_counter() verändert
        self.flag_status_aktiv = False
        self.flag_status_geblockt = True
        self.flag_status_bereit = False
        self.flag_jetzt_einschalten = False
        self.cnt_restlaufzeit = self.laufzeit # für nächste aktiv-Phase re-initialisieren
