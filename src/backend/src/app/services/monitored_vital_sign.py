from app.services.buffered_vital_sign import BufferedVitalSign

class MonitoredVitalSign:
    def __init__(self, encounter_id: int):
        self.encounter_id = encounter_id
        ecg = BufferedVitalSign("ecg")
        spo2 = BufferedVitalSign("spo2")
        self.buffers = {"ecg" : ecg,
                        "spo2" : spo2}

    def add_buffer(self, vitalName):
        buf = BufferedVitalSign(vitalName)
        self.buffers[vitalName] = buf

    def get_buffers(self):
        return self.buffers

    def get_encounter_id(self):
        return self.encounter_id
