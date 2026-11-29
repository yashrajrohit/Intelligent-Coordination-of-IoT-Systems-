"""
Device models for the IoT coordination simulation.
Each device models capacity, power profile, response time, availability,
secondary effects, and gradual intensity ramping based on response_time.
"""


class BaseDevice:
    def __init__(self, name, max_power, response_time):
        self.name = name
        self.max_power = max_power
        self.response_time = response_time  # minutes to reach full change
        self.intensity = 0.0
        self.target_intensity = 0
        self.is_available = True

    def operate(self, intensity):
        if not self.is_available:
            self.target_intensity = 0
            self.intensity = 0.0
            return
        self.target_intensity = max(0, min(100, intensity))

    def step(self, dt_minutes=1):
        """Advance actual operating intensity toward target_intensity using response_time."""
        if not self.is_available:
            self.target_intensity = 0
            self.intensity = 0.0
            return

        if self.response_time <= 0:
            self.intensity = float(self.target_intensity)
            return

        max_step = (100.0 / self.response_time) * dt_minutes
        diff = self.target_intensity - self.intensity
        if abs(diff) <= max_step:
            self.intensity = float(self.target_intensity)
        elif diff > 0:
            self.intensity += max_step
        else:
            self.intensity -= max_step

    def get_energy_consumption(self):
        return self.max_power * (self.intensity / 100.0)


class AirPurifier(BaseDevice):
    def __init__(self):
        super().__init__(name="Air Purifier", max_power=200, response_time=5)
        self.maximum_capacity = 20  # ug/m3 per hour
        self.heat_generation = 50   # Watts at full intensity
        self.response = self.response_time

    def get_pm25_removal(self):
        return self.maximum_capacity * (self.intensity / 100.0)

    def get_heat_generation(self):
        return self.heat_generation * (self.intensity / 100.0)


class Ventilation(BaseDevice):
    def __init__(self):
        super().__init__(name="Ventilation", max_power=300, response_time=5)
        self.max_airflow = 500  # m3/hour

    def get_airflow(self):
        return self.max_airflow * (self.intensity / 100.0)


class HVAC(BaseDevice):
    def __init__(self):
        super().__init__(name="HVAC", max_power=1200, response_time=10)
        self.max_cooling = 3000  # Watts
        self.max_heating = 3000  # Watts
        self.mode = "cooling"    # "cooling" or "heating"

    def set_mode(self, mode):
        if mode in ("cooling", "heating"):
            self.mode = mode

    def get_cooling(self):
        if self.mode != "cooling":
            return 0.0
        return self.max_cooling * (self.intensity / 100.0)

    def get_heating(self):
        if self.mode != "heating":
            return 0.0
        return self.max_heating * (self.intensity / 100.0)

    def get_cooling_capacity(self):
        return self.max_cooling * (self.intensity / 100.0)


class Dehumidifier(BaseDevice):
    def __init__(self):
        super().__init__(name="Dehumidifier", max_power=500, response_time=8)
        self.max_moisture_removal = 500  # grams/hour
        self.heat_generation = 150       # Watts at full intensity

    def get_moisture_removal(self):
        return self.max_moisture_removal * (self.intensity / 100.0)

    def get_heat_generation(self):
        return self.heat_generation * (self.intensity / 100.0)


class Humidifier(BaseDevice):
    def __init__(self):
        super().__init__(name="Humidifier", max_power=300, response_time=8)
        self.max_moisture_addition = 400  # grams/hour

    def get_moisture_addition(self):
        return self.max_moisture_addition * (self.intensity / 100.0)


class ExhaustFan(BaseDevice):
    def __init__(self):
        super().__init__(name="Exhaust Fan", max_power=250, response_time=3)
        self.max_air_removal = 500  # m3/hour

    def get_air_removal(self):
        return self.max_air_removal * (self.intensity / 100.0)
