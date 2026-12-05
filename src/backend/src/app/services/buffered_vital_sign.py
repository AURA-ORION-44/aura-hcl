from datetime import datetime

class BufferedVitalSign:
    def __init__(self):
        self.values = [(datetime.now(), 2), (datetime.now(), 4)]

    def get_values(self):
        return self.values
