from app.services.buffered_vital_sign import BufferedVitalSign

class MonitoredVitalSign:
    def __init__(self):
        buf1 = BufferedVitalSign()
        buf2 = BufferedVitalSign()
        self.buffers = [buf1, buf2]

    def add_buffer(self):
        buf = BufferedVitalSign()
        self.buffers.append(buf)

    def get_buffers(self):
        self.buffers
