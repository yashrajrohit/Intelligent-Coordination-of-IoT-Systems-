#THIS IS A CENTRAL DEVICE REGISTRY 
#ALLOWS CONTROLLER TO ACCESS ALL DEVICES FROM ONE PLACE RATHER THAN IMPORTINH 
from devices import (
    AirPurifier,
    Ventilation,
    HVAC,
    Dehumidifier,
    Humidifier,
    ExhaustFan
)
class DeviceManager:
    def __init__(self):
         self.devices = {
            "air_purifier": AirPurifier(),
            "ventilation": Ventilation(),
            "hvac": HVAC(),
            "dehumidifier": Dehumidifier(),
            "humidifier": Humidifier(),
            "exhaust_fan": ExhaustFan()
        }

    def display_devices(self):
        for name, device in self.devices.items():

            print(
                name,
                "| Available:", device.is_available,
                "| Intensity:", device.intensity
            )

    def get_total_energy(self):

        total = 0

        for device in self.devices.values():
            total += device.get_energy_consumption()

        return total