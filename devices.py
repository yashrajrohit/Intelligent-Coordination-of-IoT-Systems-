"""
in this file we will model the devices threshold values and other vaues 
"""

class AirPurifier:
    def __init__(self):
        self.name = "Air Purifier"
        self.maximum_capacity = 20  #microgram per cubic meter per hour 
        self.max_power = 200 #in watts 
        self.heat_generation = 50 #watts at full intensity

        #operating 
        self.intensity = 0 
        self.is_available = True 

        #response time for simulation 
        self.response = 5 
    
    def operate(self,intensity):
        if not self.is_available:
            self.is_available = 0 
            return 
        #restricting the intensity from 0 to 100 
        self.intensity = max(0,min(100,intensity))

    def get_pm25_removal(self):
        return self.maximum_capacity * (self.intensity / 100)

    def get_energy_consumption(self):
        return self.max_power * (self.intensity/100)
    def get_heat_generation(self):
        return self.heat_generation * (self.intensity / 100)

class Ventilation:
    def __init__(self):
        self.max_airflow = 500       # m3/hour
        self.max_power = 300         # Watts
        self.intensity = 0
        self.is_available = True
        self.response_time = 5

    def operate(self, intensity):
        if not self.is_available:
            self.intensity = 0
            return

        self.intensity = max(0, min(100, intensity))

    def get_airflow(self):
        return self.max_airflow * self.intensity / 100

    def get_energy_consumption(self):
        return self.max_power * self.intensity / 100

class HVAC:
    def __init__(self):
        self.name = "HVAC"
        self.max_cooling = 3000       # Watts
        self.max_power = 1200         # Watts
        self.intensity = 0
        self.is_available = True
        self.response_time = 10       # Minutes

    def operate(self, intensity):
        if not self.is_available:
            self.intensity = 0
            return
        self.intensity = max(0, min(100, intensity))

    def get_cooling(self):
        return self.max_cooling * (self.intensity / 100)

    def get_cooling_capacity(self):
        return self.max_cooling * (self.intensity / 100)

    def get_energy_consumption(self):
        return self.max_power * (self.intensity / 100)

class Dehumidifier:
    def __init__(self):
        self.name = "Dehumidifier"
        self.max_moisture_removal = 500  # Grams/hour
        self.max_power = 500  # Watts
        self.heat_generation = 150 # Watts
        self.intensity = 0
        self.is_available = True
        self.response_time = 8 # Minutes

    def operate(self, intensity):
        if not self.is_available:
            self.intensity = 0
            return

        self.intensity = max(0, min(100, intensity))

    def get_moisture_removal(self):
        return self.max_moisture_removal * (self.intensity / 100)

    def get_energy_consumption(self):
        return self.max_power * (self.intensity / 100)

    def get_heat_generation(self):
        return self.heat_generation * (self.intensity / 100)

class Humidifier:
    def __init__(self):
        self.name = "Humidifier"
        self.max_moisture_addition = 400  # Grams/hour
        self.max_power = 300              # Wa        tts
        self.intensity = 0
        self.is_available = True
        self.response_time = 8            # Minutes

    def operate(self, intensity):
        if not self.is_available:
            self.intensity = 0
            return
        self.intensity = max(0, min(100, intensity))
    
    def get_moisture_addition(self):
        return self.max_moisture_addition * (self.intensity / 100)
    
    def get_energy_consumption(self):
        return self.max_power * (self.intensity / 100)


class ExhaustFan:
    def __init__(self):
        self.name = "Exhaust Fan"
        self.max_air_removal = 500       # m³/hour
        self.max_power = 250             # Watts
        self.intensity = 0
        self.is_available = True
        self.response_time = 3           # Minutes

    def operate(self, intensity):
        if not self.is_available:
            self.intensity = 0
            return
        self.intensity = max(0, min(100, intensity))

    def get_air_removal(self):
        return self.max_air_removal * (self.intensity / 100)

    def get_energy_consumption(self):
        return self.max_power * (self.intensity / 100)


    