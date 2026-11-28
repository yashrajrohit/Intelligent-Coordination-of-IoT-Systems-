
import matplotlib.pyplot as plt
import os


class Evaluation:

    def __init__(self):
        self.time_values = []

        self.temperature_values = []
        self.humidity_values = []
        self.co2_values = []
        self.pm25_values = []

        self.energy_values = []

        self.device_intensities = {
            "HVAC": [],
            "Ventilation": [],
            "Air Purifier": [],
            "Dehumidifier": [],
            "Humidifier": [],
            "Exhaust Fan": []
        }

    def record(self, environment, device_manager, current_time):

        self.time_values.append(current_time)

        self.temperature_values.append(environment.temperature)
        self.humidity_values.append(environment.humidity)
        self.co2_values.append(environment.co2)
        self.pm25_values.append(environment.pm25)

        devices = device_manager.devices

        # Record device operating intensities
        mapping = {
            "HVAC": "hvac",
            "Ventilation": "ventilation",
            "Air Purifier": "air_purifier",
            "Dehumidifier": "dehumidifier",
            "Humidifier": "humidifier",
            "Exhaust Fan": "exhaust_fan"
        }

        for label, name in mapping.items():
            self.device_intensities[label].append(
                devices[name].intensity
            )

        # Energy consumed during one minute (Wh)
        total_power = device_manager.get_total_energy()
        self.energy_values.append(total_power / 60)

    def calculate_compliance(self, values, condition):

        if not values:
            return 0

        compliant = sum(
            1 for value in values if condition(value)
        )

        return compliant / len(values) * 100

    def display_results(self):

        temperature = self.calculate_compliance(
            self.temperature_values,
            lambda x: 22 <= x <= 25
        )

        humidity = self.calculate_compliance(
            self.humidity_values,
            lambda x: 40 <= x <= 60
        )

        co2 = self.calculate_compliance(
            self.co2_values,
            lambda x: x < 800
        )

        pm25 = self.calculate_compliance(
            self.pm25_values,
            lambda x: x < 15
        )

        total_energy = sum(self.energy_values)

        print("\n========== SIMULATION EVALUATION ==========")
        print(f"Temperature Compliance: {temperature:.2f}%")
        print(f"Humidity Compliance: {humidity:.2f}%")
        print(f"CO2 Compliance: {co2:.2f}%")
        print(f"PM2.5 Compliance: {pm25:.2f}%")
        print(f"Total Energy Consumption: {total_energy:.2f} Wh")
        print("===========================================")

        self.generate_graphs()

    def generate_graphs(self):

        os.makedirs("plots", exist_ok=True)
        hours = [t / 60 for t in self.time_values]

        # GRAPH 1: Environmental parameters
        fig, axes = plt.subplots(2, 2, figsize=(12, 8))

        parameters = [
            ("Temperature (°C)", self.temperature_values, 25),
            ("Humidity (%)", self.humidity_values, 60),
            ("CO2 (ppm)", self.co2_values, 800),
            ("PM2.5 (µg/m³)", self.pm25_values, 15)
        ]

        for ax, (label, values, limit) in zip(
            axes.flatten(), parameters
        ):
            ax.plot(hours, values, label=label)
            ax.axhline(
                y=limit,
                linestyle="--",
                label="Upper target"
            )
            ax.set_title(label)
            ax.set_xlabel("Simulation Time (Hours)")
            ax.set_ylabel(label)
            ax.legend()
            ax.grid(True)

        plt.tight_layout()
        plt.savefig("plots/environmental_parameters.png", dpi=200)
        plt.close()

        # GRAPH 2: Device operating levels
        plt.figure(figsize=(12, 6))

        for name, values in self.device_intensities.items():
            plt.plot(hours, values, label=name)

        plt.title("IoT Device Operating Levels")
        plt.xlabel("Simulation Time (Hours)")
        plt.ylabel("Operating Intensity (%)")
        plt.ylim(0, 105)
        plt.legend()
        plt.grid(True)
        plt.tight_layout()

        plt.savefig("plots/device_operating_levels.png", dpi=200)
        plt.close()

        # GRAPH 3: Cumulative energy consumption
        cumulative_energy = []
        total = 0

        for energy in self.energy_values:
            total += energy
            cumulative_energy.append(total / 1000)

        plt.figure(figsize=(10, 5))

        plt.plot(hours, cumulative_energy)

        plt.title("Cumulative Energy Consumption")
        plt.xlabel("Simulation Time (Hours)")
        plt.ylabel("Energy Consumption (kWh)")
        plt.grid(True)
        plt.tight_layout()

        plt.savefig("plots/energy_consumption.png", dpi=200)
        plt.close()

        print("\nGraphs saved successfully in the plots folder.")
