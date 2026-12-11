import sys
import os
import importlib
import logging
import math
import threading
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path


#if not __package__:
    # Make CLI runnable from source tree with
    #    python src/package
    #package_source_path = os.path.dirname(os.path.dirname("../intellipy-main/intellipy-main/src/"))
package_source_path = (
    Path(__file__).resolve().parent
    / "intellipy-main"
    / "intellipy-main"
    / "src"
)
sys.path.insert(0, str(package_source_path))

logger = logging.getLogger(__name__)

NBP = ("non-invasive blood pressure", "NBP", "NOM_PRESS_BLD_NONINV")
ART = ("Arterial Blood Pressure (ABP)", "ART", "NOM_PRESS_BLD_ART_ABP")

VITAL_SIGNS = {
    "ECG": {"kind": "wave", "max_samples": 2500, "labels": {"ECG-II", "ECG Lead II", "NOM_ECG_ELEC_POTL_II"}},
    "ECG_I": {"kind": "wave", "max_samples": 2500, "labels": {"ECG-I", "ECG Lead I", "NOM_ECG_ELEC_POTL_I"}},
    "ECG_III": {"kind": "wave", "max_samples": 2500, "labels": {"ECG-III", "ECG Lead III", "NOM_ECG_ELEC_POTL_III"}},
    "PLETH": {"kind": "wave", "max_samples": 1250, "labels": {"Pleth", "PLETH wave label", "NOM_PLETH"}},
    "RESP": {"kind": "wave", "max_samples": 625, "labels": {"Resp", "Imedance RESP wave", "NOM_RESP"}},
    "ART_WAVE": {"kind": "wave", "max_samples": 1250, "labels": set(ART)},
    "CVP_WAVE": {"kind": "wave", "max_samples": 1250,
                 "labels": {"CVP", "Central Venous Pressure (CVP)", "NOM_PRESS_BLD_VEN_CENT"}},
    "CO2_WAVE": {"kind": "wave", "max_samples": 625, "labels": {"CO2", "CO2 concentration", "NOM_AWAY_CO2"}},
    "FC": {"kind": "numeric", "max_samples": 500, "labels": {"HR", "Heart Rate", "NOM_ECG_CARD_BEAT_RATE"}},
    "SpO2": {"kind": "numeric", "max_samples": 500,
             "labels": {"SpO2", "Arterial Oxigen Saturation", "NOM_PULS_OXIM_SAT_O2"}},
    "RR": {"kind": "numeric", "max_samples": 500, "labels": {"RR", "Respiration Rate", "NOM_RESP_RATE"}},
    "CVP": {"kind": "numeric", "max_samples": 500,
            "labels": {"CVP", "Central Venous Pressure (CVP)", "NOM_PRESS_BLD_VEN_CENT"}},
    "EtCO2": {"kind": "numeric", "max_samples": 500, "labels": {"EtCO2", "151728", "NOM_AWAY_CO2_ET"}},
    "TEMP": {"kind": "numeric", "max_samples": 500, "labels": {"Temp", "Unspecific Temperature", "NOM_TEMP"}},
}
for _part in ("SYS", "DIA", "MEAN"):
    VITAL_SIGNS[f"NBP_{_part}"] = {"kind": "numeric", "max_samples": 500, "labels": {f"{n}_{_part}" for n in NBP}}
    VITAL_SIGNS[f"ART_{_part}"] = {"kind": "numeric", "max_samples": 500, "labels": {f"{n}_{_part}" for n in ART}}

MAX_TIME_JUMP_BACK = 5.0


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


WAVE_CLASS = "NOM_MOC_VMO_METRIC_SA_RT"  # courbes
NUM_CLASS = "NOM_MOC_VMO_METRIC_NU"      # valeurs numériques
MONITOR_CLASSES = [WAVE_CLASS, NUM_CLASS]


class MonitorReader:
    """Une seule connexion au moniteur, partagée par tous les HumanStream.

    port=None : même comportement que simple/client.py -> IntellivueClient("udp").
    """

    def __init__(self, port=None, timeout=3.0, retry_seconds=3.0, client_factory=None):
        self.port = port
        self.timeout = timeout
        self.retry_seconds = retry_seconds
        self.client_factory = client_factory
        self.connected = False
        self._subscribers = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    def subscribe(self, callback):
        with self._lock:
            if callback not in self._subscribers:
                self._subscribers.append(callback)

    def unsubscribe(self, callback):
        with self._lock:
            if callback in self._subscribers:
                self._subscribers.remove(callback)
            nobody_left = not self._subscribers
        if nobody_left:
            self.stop(wait=False)

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            if not self._stop.is_set():
                return
            self._thread.join(timeout=self.timeout + 2)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="MonitorReader")
        self._thread.start()

    def stop(self, wait=True):
        self._stop.set()
        if wait and self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout=self.timeout + 2)

    def _make_client(self):
        if self.client_factory:
            return self.client_factory(self.port, self.timeout)
        from intellipy.client import IntellivueClient
        # didn't work
        #intelli = importlib.import_module("app.utils.vital_signs.intellipy-main.intellipy-main.src.intellipy.client")

        if self.port is None:
            print("-------------------------running IntellivueClient('udp') ---------------------")
            return IntellivueClient("udp")
        print("-------------------------running IntellivueClient('udp', portNumber=self.port, timeout=self.timeout) ---------------------")
        return IntellivueClient("udp", portNumber=self.port, timeout=self.timeout)

    def _run(self):
        while not self._stop.is_set():
            try:
                logger.info("Création du client...")
                client = self._make_client()
                with client:
                    logger.info("Association en cours (attente de l'annonce du moniteur)...")
                    client.associate()
                    logger.info("Associé, énumération des signaux...")
                    signals = client.enumerate(classes=MONITOR_CLASSES)
                    client.set_wave_priority([s for s in signals if s.kind == "wave"])
                    self.connected = True
                    logger.info("Connecté au moniteur (%d signaux).", len(signals))
                    for sample in client.stream(classes=MONITOR_CLASSES):
                        if self._stop.is_set():
                            break
                        with self._lock:
                            subscribers = list(self._subscribers)
                        for callback in subscribers:
                            try:
                                callback(sample)
                            except Exception:
                                logger.exception("Erreur chez un abonné du moniteur.")
            except Exception as error:
                logger.warning("Moniteur indisponible (%s: %s). Nouvel essai dans %s s.",
                               type(error).__name__, error, self.retry_seconds)
            self.connected = False
            self._stop.wait(self.retry_seconds)

class HumanStream:
    shared_reader = None

    def __init__(self, encounter_id, vital_sign, max_samples=None, reader=None, autostart=True):
        vital_sign = vital_sign.strip()
        if vital_sign not in VITAL_SIGNS:
            raise ValueError(f"Constante non supportée '{vital_sign}'. Valeurs autorisées : {tuple(VITAL_SIGNS)}")
        if max_samples is None:
            max_samples = VITAL_SIGNS[vital_sign]["max_samples"]
        if isinstance(max_samples, bool) or not isinstance(max_samples, int) or max_samples <= 0:
            raise ValueError("max_samples doit être un entier strictement positif.")

        self.encounter_id = encounter_id
        self.vital_sign = vital_sign
        self.max_samples = max_samples
        self.kind = VITAL_SIGNS[vital_sign]["kind"]
        self.labels = VITAL_SIGNS[vital_sign]["labels"]

        if reader is None:
            if HumanStream.shared_reader is None:
                HumanStream.shared_reader = MonitorReader()
            reader = HumanStream.shared_reader
        self.reader = reader

        self._values = deque(maxlen=max_samples)
        self._lock = threading.Lock()
        self._origin = None
        self._last_seconds = None

        if autostart:
            self.start()

    def start(self):
        self.reader.subscribe(self.ingest_intellipy_sample)
        self.reader.start()

    def stop(self):
        self.reader.unsubscribe(self.ingest_intellipy_sample)

    @property
    def connected(self):
        return self.reader.connected

    def add_value(self, value, timestamp=None):
        with self._lock:
            self._values.append((timestamp or datetime.now(), value))

    def ingest_intellipy_sample(self, sample, reference_time=None):
        if not isinstance(sample, dict):
            raise TypeError("Un échantillon intellipy doit être un dictionnaire.")

        names = {sample.get("label"), sample.get("object_label")}
        if sample.get("kind") != self.kind or not names & self.labels:
            return 0

        if self.kind == "numeric":
            times, values = [sample.get("time")], [sample.get("value")]
        else:
            times, values = sample.get("time") or [], sample.get("wave") or []
            if not sample.get("sampling_rate") or len(times) != len(values):
                return 0

        added = 0
        for seconds, value in zip(times, values):
            if not _is_number(value):
                continue
            if _is_number(seconds):
                if self._last_seconds is not None and seconds < self._last_seconds - MAX_TIME_JUMP_BACK:
                    self._origin = None
                self._last_seconds = seconds
                if self._origin is None:
                    self._origin = (reference_time or datetime.now()) - timedelta(seconds=seconds)
                timestamp = self._origin + timedelta(seconds=seconds)
            else:
                timestamp = reference_time or datetime.now()
            self.add_value(value, timestamp)
            added += 1
        return added

    def get_values(self):
        with self._lock:
            return list(self._values)

    def get_latest(self):
        with self._lock:
            return self._values[-1] if self._values else None

    def clear(self):
        with self._lock:
            self._values.clear()
            self._origin = None
            self._last_seconds = None


if __name__ == "__main__":
    import time

    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    fc, spo2, ecg = (HumanStream(1, name) for name in ("FC", "SpO2", "ECG"))  # démarrent seuls
    try:
        while True:
            time.sleep(1)
            if not fc.connected:
                print("En attente du moniteur...")
                continue
            fc_last, spo2_last = fc.get_latest(), spo2.get_latest()
            print(f"FC = {fc_last[1] if fc_last else '--'} bpm | SpO2 = {spo2_last[1] if spo2_last else '--'} % "
                  f"| ECG : {len(ecg.get_values())} points")
    except KeyboardInterrupt:
        print("Arrêt.")
    finally:
        for stream in (fc, spo2, ecg):
            stream.stop()
