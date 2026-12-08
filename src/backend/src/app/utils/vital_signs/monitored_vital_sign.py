from app.utils.vital_signs.buffered_vital_sign import BufferedVitalSign

class MonitoredVitalSign:
    def __init__(self, encounter_id: int):
        self.encounter_id = encounter_id
        # ------ those on global monitoring
        ecg = BufferedVitalSign("ecg", False)
        spo2 = BufferedVitalSign("spo2", True)
        # pression artérielle (invasive ou non invasive): courbe quand invasive
        pa = BufferedVitalSign("pa", True)
        # si le patient est intubé
        etco2 =  BufferedVitalSign("etco2", True)
        # ------ the rest
        # I don't think there are any
        self.buffers = {"ecg" : ecg,
                        "spo2" : spo2,
                        "pa" : pa,
                        "etco2" : etco2}

    def add_buffer(self, vitalName):
        buf = BufferedVitalSign(vitalName)
        self.buffers[vitalName] = buf

    def get_buffers(self):
        return self.buffers

    def get_encounter_id(self):
        return self.encounter_id
