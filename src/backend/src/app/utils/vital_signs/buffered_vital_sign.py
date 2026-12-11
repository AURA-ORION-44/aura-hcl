import datetime as dt
import threading


class BufferedVitalSign:
    def __init__(self, vitalName, isUnique, max_samples=None):
        self.vitalName = vitalName
        # shows if the values represent a single number or should be shown on a chart
        self.isUnique = isUnique
        if max_samples is None:
            max_samples = 500 if isUnique else 2500
        self.max_samples = max_samples
        self.values = []

    def add_value(self, value, timestamp=None):
        self.values.append((timestamp or dt.datetime.now(), value))
        if len(self.values) > self.max_samples:
            del self.values[:len(self.values) - self.max_samples]

    def get_values(self):
        return list(self.values)
