# Modellierung und Simulation des Energiespeichers
"""
Der Energiespeicher kann laden, entladen.
Die Kapazität des Speichers hängt in der Regel von der Dimensionierung der PV-Anlage ab
Im Internet wird auf Beratungsseiten häufig empfohlen kapazität = kwPeak_PV-Anlage

Nicht berücksichtigt in der Modellierung des Energiespeichers werden:
    - untere Entladegrenze und obere Ladegrenze
    - Speicherverluste, Wandlungsverluste usw.
    - maximale Lade-/Entladeleistung in kW

--> Für die Modellierung wird nur die real nutzbare Speicherkapazität betrachtet
--> Es wird davon ausgegangen, dass immer alles ge-/entladen werden kann, was gewünscht ist

"""

import pv_anlage

class Energiespeicher:
    """
    Attributes:
        dimensionierungsfaktor_pv (float): Faktor [0.0, 1.0] der kwPeak-Leistung der PV-Anlage
        kwpeak_pv_anlage (int): kwPeak-Leistung der PV-Anlage
    """


    def __init__(self, kwpeak_pv_anlage: int, dimensionierungsfaktor_pv: float):
        self.kapazitaet = kwpeak_pv_anlage * dimensionierungsfaktor_pv
        
        self.ladestand = 0.0 # bzw. self.untere_entladegrenze zum Start
        self.menge_ENTladen = 0.0
        self.menge_geladen = 0.0
        self.restkapazitaet_zum_laden = self.kapazitaet - self.ladestand
        self.restkapazitaet_zum_ENTladen = self.ladestand
        

    def get_nutzkapazitaet(self):
        """
        Rückgabe der gesamten (nutzbaren) Speicherkapazität in kWh für Systeminfo (Messeinrichtung)
        """
        return self.kapazitaet
    

    def get_ladestand(self):
        """
        Rückgabe des aktuellen Ladestands des Speichers in kWh für Systeminfo (Messeinrichtung)
        """
        return self.ladestand
    

    def get_menge_zuletzt_geladen(self):
        """
        Rückgabe der im aktuellen Zeitschritt in den Speicher geladenen Energiemenge in kWh.
        """
        rueckgabewert = self.menge_geladen
        self.menge_geladen = 0.0
        return rueckgabewert
    
    def get_menge_zuletzt_ENTladen(self):
        """
        Rückgabe der im aktuellen Zeitschritt in den Speicher geladenen Energiemenge in kWh.
        """
        rueckgabewert = self.menge_ENTladen
        self.menge_ENTladen = 0.0
        return rueckgabewert
    



    def _aktualisiere_restkapazitaet_zum_laden(self):
        self.restkapazitaet_zum_laden = self.kapazitaet - self.ladestand


    def _aktualisiere_restkapazitaet_zum_ENTladen(self):
        self.restkapazitaet_zum_ENTladen = self.ladestand


    def get_restkapazitaet_zum_laden(self):
        """
        Gibt zurück, wie viel kWh noch geladen werden kann.
        """
        self._aktualisiere_restkapazitaet_zum_laden()
        return self.restkapazitaet_zum_laden


    def get_restkapazitaet_zum_ENTladen(self):
        """
        Gibt zurück, wie viel kWh noch geladen werden kann.
        """
        self._aktualisiere_restkapazitaet_zum_ENTladen()
        return self.restkapazitaet_zum_ENTladen


    def lade(self, menge_kwh: float) -> float:
        """
        Prüfung erfolgt direkt anhand der verfügbaren Restkapazität zum Laden.
        :param menge_kwh: Lädt Strom ein. 

        :return restmenge_kwh: Gibt zurück, was nicht (mehr) gespeichert werden konnte.
        Reststrommenge für Verrechnung im Caller
        """

        # Pruefen, wieviel geladen werden kann:        
        self._aktualisiere_restkapazitaet_zum_laden()
    
        if self.restkapazitaet_zum_laden >= menge_kwh:
            self.menge_geladen = menge_kwh
            self.ladestand += self.menge_geladen
            restmenge_kwh = 0 # alles konnte in Speicher geladen werden, kein Rest übrig!
            print(f"{self.menge_geladen} kWh wurden in Speicher geladen. Neuer Ladestand: {self.ladestand} kWh.")
        else:
            self.menge_geladen = self.restkapazitaet_zum_laden
            self.ladestand += self.menge_geladen
            restmenge_kwh = menge_kwh - self.menge_geladen # es konnte nicht alles geladen werden, Rest zurück!
            print(f"{self.menge_geladen} kWh wurden in Speicher geladen. Neuer Ladestand: {self.ladestand} kWh. SPEICHER VOLL.")
            
        self._aktualisiere_restkapazitaet_zum_laden()
        return restmenge_kwh


    def entlade(self, menge_kwh):
        """
        Prüfung erfolgt direkt anhand der verfügbaren Restkapazität zum Entladen.

        Returns:
        eingegebenen Parameter der Strommenge für Verrechnung im Caller
        """


        # Pruefen, wieviel ENTladen werden kann: 
        self._aktualisiere_restkapazitaet_zum_ENTladen()
    
        if self.restkapazitaet_zum_ENTladen >= menge_kwh:
            self.menge_ENTladen = menge_kwh
            self.ladestand -= self.menge_ENTladen
            restmenge_kwh = 0 # alles konnte aus Speicher entladen werden, kein Rest übrig!
            print(f"{self.menge_ENTladen} kWh wurden aus Speicher entladen. Neuer Ladestand: {self.ladestand} kWh.")

        else:
            self.menge_ENTladen = self.restkapazitaet_zum_ENTladen
            self.ladestand -= self.menge_ENTladen
            restmenge_kwh = menge_kwh - self.menge_ENTladen # es konnte nicht alles entladen werden, Rest zurück!
            print(f"{self.menge_ENTladen} kWh wurden aus Speicher entladen. Neuer Ladestand: {self.ladestand} kWh. SPEICHER LEER.")

        self._aktualisiere_restkapazitaet_zum_ENTladen()
        return restmenge_kwh
