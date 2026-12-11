import logging
import threading
from datetime import datetime

from app.utils.vital_signs.buffered_vital_sign import BufferedVitalSign
from app.utils.vital_signs.human_stream import HumanStream, VITAL_SIGNS

logger = logging.getLogger(__name__)

# constante HumanStream -> nom du buffer (à adapter selon ce que tu veux alimenter)
BUFFER_FOR = {
    "ECG": "ecg",
    "SpO2": "spo2",
    "ART_WAVE": "pa",
    "EtCO2": "etco2",
}


class MonitoredVitalSign:
    def __init__(self, encounter_id: int, is_human: bool = True, vital_signs: list = None):
        self.encounter_id = encounter_id
        self.human_streams_list = []
        self.vital_signs = vital_signs if vital_signs is not None else list(VITAL_SIGNS.keys())

        self._last_sent = {}       # vital_sign -> dernier timestamp déjà copié dans le buffer
        self._was_connected = {}   # pour ne loguer « non connecté » qu'une fois par changement d'état
        self._stop = threading.Event()
        self._thread = None
        self._buffers_lock = threading.Lock()
        self._added = {}           # buffer -> nombre total de points ajoutés
        self._read = {}            # buffer -> nombre de points déjà renvoyés par get_latest

        # ------ ceux du monitoring global
        # pression artérielle (invasive ou non invasive) : courbe quand invasive
        # etco2 : si le patient est intubé
        self.buffers = {
            "ecg": BufferedVitalSign("ecg", False),
            "spo2": BufferedVitalSign("spo2", True),
            "pa": BufferedVitalSign("pa", True),
            "etco2": BufferedVitalSign("etco2", True),
        }
        for name in self.buffers:
            self._init_buffer(name)

    def _init_buffer(self, name):
        self._added[name] = 0
        self._read[name] = 0

    def create_human_streams(self):
        # chaque HumanStream démarre seul (autostart) et se connecte au moniteur
        for vital_sign in self.vital_signs:
            self.human_streams_list.append(HumanStream(self.encounter_id, vital_sign))

    def add_buffer(self, vitalName, isUnique=True):
        self.buffers[vitalName] = BufferedVitalSign(vitalName, isUnique)
        self._init_buffer(vitalName)

    def get_buffers(self):
        return self.buffers

    def get_encounter_id(self):
        return self.encounter_id

    def get_human_stream(self, vital_sign, max_samples=None):
        return HumanStream(self.encounter_id, vital_sign, max_samples)

    def update_buffer(self, buffer_name, value, timestamp=None):
        if buffer_name not in self.buffers:
            raise ValueError(f"Vital sign '{buffer_name}' is not monitored.")
        self.buffers[buffer_name].add_value(value, timestamp)
        with self._buffers_lock:
            self._added[buffer_name] += 1

    def get_latest(self, buffer_name):
        """Points du buffer ajoutés depuis le dernier appel : liste de (timestamp, valeur)."""
        if buffer_name not in self.buffers:
            raise ValueError(f"Vital sign '{buffer_name}' is not monitored.")
        values = self.buffers[buffer_name].get_values()
        with self._buffers_lock:
            new_count = min(self._added[buffer_name] - self._read[buffer_name], len(values))
            self._read[buffer_name] = self._added[buffer_name]
        return values[-new_count:] if new_count > 0 else []

    def _update_buffers(self, verbose=False):
        print("--------------------buffers updates-------------------")
        while not self._stop.wait(0.2):
            for stream in self.human_streams_list:
                name = stream.vital_sign
                buffer_name = BUFFER_FOR.get(name)
                if buffer_name is None:
                    continue

                if not stream.connected:
                    if verbose and self._was_connected.get(name, True):
                        logger.info("Stream %s non connecté.", name)
                    self._was_connected[name] = False
                    continue
                if verbose and not self._was_connected.get(name, False):
                    logger.info("Stream %s connecté.", name)
                self._was_connected[name] = True

                last = self._last_sent.get(name)
                for timestamp, value in stream.get_values():  # copie prise sous verrou
                    if last is None or timestamp > last:
                        self.update_buffer(buffer_name, value, timestamp)
                        last = timestamp
                self._last_sent[name] = last

    def run(self, verbose=False):
        if not self.human_streams_list:
            self.create_human_streams()
        self._thread = threading.Thread(target=self._update_buffers, kwargs={"verbose": verbose},
                                        daemon=True, name="MonitoredVitalSign")
        self._thread.start()

    def stop(self):
        self._stop.set()
        for stream in self.human_streams_list:
            stream.stop()


if __name__ == "__main__":
    import time
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    monitored = MonitoredVitalSign(12345, vital_signs=["ECG", "SpO2", "ART_WAVE", "EtCO2"])
    monitored.run(verbose=True)
    try:
        while True:
            time.sleep(2)
            for s in monitored.human_streams_list:
                print(f"{s.vital_sign:9} {len(s.get_values()):5} valeurs | dernier : {s.get_latest()}")
                print(f"{monitored.buffers['ecg'].get_values()}")
            print("-" * 40)
    except KeyboardInterrupt:
        monitored.stop()
