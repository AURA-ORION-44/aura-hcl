from app.services.buffered_vital_sign import BufferedVitalSign

class MonitoredVitalSign:
    def __init__(self, encounter_id: int):
        self.encounter_id = encounter_id
        buf1 = BufferedVitalSign()
        buf2 = BufferedVitalSign()
        self.buffers = [buf1, buf2]

    def add_buffer(self):
        buf = BufferedVitalSign()
        self.buffers.append(buf)

    def get_buffers(self):
        return self.buffers

    def get_encounter_id(self):
        return self.encounter_id
