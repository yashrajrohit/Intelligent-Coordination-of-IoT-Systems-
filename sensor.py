#simulating the environmental reading for central controller 
import random


class Sensor:

    def __init__(self, name, parameter, reporting_interval):

        self.name = name
        self.parameter = parameter
        self.reporting_interval = reporting_interval

        self.last_reading_time = -self.reporting_interval

    def read(self, actual_value, current_time):

        # Check whether sensor should report
        if current_time - self.last_reading_time < self.reporting_interval:
            return None

        # Simulate small measurement noise
        noise = random.uniform(-0.5, 0.5)

        reading = actual_value + noise

        self.last_reading_time = current_time

        return {
            "sensor": self.name,
            "parameter": self.parameter,
            "value": reading,
            "timestamp": current_time
        }