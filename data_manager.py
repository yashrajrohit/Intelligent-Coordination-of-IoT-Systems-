"""
to manage missing readings 
delayed readings stale readings invalid readings 
"""

class DataManager:
    def __init__(self):
        self.latest_reading = {}
        self.max_age = {
            "temperature": 2,
            "humidity": 2,
            "co2": 4,
            "pm25": 6
        }

    def process_reading(self,reading):
        if reading is None:
            return False
        parameter = reading["parameter"]
        value = reading["value"]
    #setting validation for parameters 
        limits =  {
        "temperature": (-10,60),
        "humidity": (0,100),
        "co2": (0,10000),
        "pm25": (0,1000)
        }

        minimum,maximum = limits[parameter]
        if not minimum <= value <= maximum:
            print("Invalid reading:",parameter)
            return False

        #storing latest valid reading 
        self.latest_reading[parameter] = reading 
        return True 

    def get_latest_reading(self,parameter,current_time):
        reading = self.latest_reading.get(parameter)
        if reading is None:
            return None
        age = current_time-reading["timestamp"]
        if age > self.max_age[parameter]:
            return None 
        return reading["value"]

