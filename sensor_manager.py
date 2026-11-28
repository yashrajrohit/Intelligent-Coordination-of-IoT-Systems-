#registering all environmental sensors in one place 
from sensor import Sensor

class SensorManager:

    def __init__(self):

        self.sensors = {
            "temperature": Sensor("Temperature Sensor", "temperature", 1),
            "humidity": Sensor("Humidity Sensor", "humidity", 1),
            "co2": Sensor("CO2 Sensor", "co2", 2),
            "pm25": Sensor("PM2.5 Sensor", "pm25", 3)
        }

    def collect_readings(self, environment, current_time):

        readings = []

        values = {
            "temperature": environment.temperature,
            "humidity": environment.humidity,
            "co2": environment.co2,
            "pm25": environment.pm25
        }

        for parameter, sensor in self.sensors.items():

            reading = sensor.read(
                values[parameter],
                current_time
            )

            if reading is not None:
                readings.append(reading)

        return readings