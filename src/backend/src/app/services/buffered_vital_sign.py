import datetime as dt

class BufferedVitalSign:
    def __init__(self, vitalName, isUnique):
        self.vitalName = vitalName
        # shows if the values reprresent a single number or should be shown on a chart
        self.isUnique = isUnique
        self.values = [(dt.datetime.now()-dt.timedelta(seconds=6), 1),
            (dt.datetime.now()-dt.timedelta(seconds=5), 7),
            (dt.datetime.now()-dt.timedelta(seconds=4), 3),
            (dt.datetime.now()-dt.timedelta(seconds=3), 11),
            (dt.datetime.now()-dt.timedelta(seconds=2), 1),
            (dt.datetime.now()-dt.timedelta(seconds=1), 5),
            (dt.datetime.now(), 17)]

    def get_values(self):
        return self.values
