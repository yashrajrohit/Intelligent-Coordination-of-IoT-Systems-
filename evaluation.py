"""
Evaluation module: tracks all 6 assignment metrics (Compliance, Energy, Response Time,
Stability, Operational Efficiency, Fault Tolerance) and generates result plots.
"""
import os
import matplotlib.pyplot as plt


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
            "Exhaust Fan": [],
        }

        self.fault_minutes = 0
        self.fallback_active_minutes = 0

    def record(self, environment, device_manager, current_time):
        self.time_values.append(current_time)
        self.temperature_values.append(environment.temperature)
        self.humidity_values.append(environment.humidity)
        self.co2_values.append(environment.co2)
        self.pm25_values.append(environment.pm25)

        devices = device_manager.devices
        mapping = {
            "HVAC": "hvac",
            "Ventilation": "ventilation",
            "Air Purifier": "air_purifier",
            "Dehumidifier": "dehumidifier",
            "Humidifier": "humidifier",
            "Exhaust Fan": "exhaust_fan",
        }

        for label, name in mapping.items():
            self.device_intensities[label].append(devices[name].intensity)

        # Energy consumed during one minute (Wh)
        total_power = device_manager.get_total_energy()
        self.energy_values.append(total_power / 60.0)

        # Track fault-tolerance operation
        any_unavailable = any(not d.is_available for d in devices.values())
        if any_unavailable:
            self.fault_minutes += 1
            if devices["exhaust_fan"].intensity > 0:
                self.fallback_active_minutes += 1

    def calculate_compliance(self, values, condition):
        if not values:
            return 0.0
        compliant = sum(1 for value in values if condition(value))
        return compliant / len(values) * 100.0

    def calculate_initial_response_time(self, values, condition):
        """Return first minute index where parameter enters its acceptable range."""
        for idx, value in enumerate(values):
            if condition(value):
                return idx
        return None

    def calculate_stability_switches(self):
        """Count meaningful intensity changes (>5%) across all devices."""
        switches = 0
        for series in self.device_intensities.values():
            for i in range(1, len(series)):
                if abs(series[i] - series[i - 1]) > 5.0:
                    switches += 1
        return switches

    def calculate_operational_efficiency(self):
        """Return average number of simultaneously active devices per minute."""
        if not self.time_values:
            return 0.0
        total_active = 0
        for i in range(len(self.time_values)):
            total_active += sum(
                1 for series in self.device_intensities.values() if series[i] > 0
            )
        return total_active / len(self.time_values)

    def display_results(self):
        temp_cond = lambda x: 22.0 <= x <= 25.0
        hum_cond = lambda x: 40.0 <= x <= 60.0
        co2_cond = lambda x: x < 800.0
        pm25_cond = lambda x: x < 15.0

        temperature = self.calculate_compliance(self.temperature_values, temp_cond)
        humidity = self.calculate_compliance(self.humidity_values, hum_cond)
        co2 = self.calculate_compliance(self.co2_values, co2_cond)
        pm25 = self.calculate_compliance(self.pm25_values, pm25_cond)

        total_energy_wh = sum(self.energy_values)
        total_energy_kwh = total_energy_wh / 1000.0

        rt_temp = self.calculate_initial_response_time(self.temperature_values, temp_cond)
        rt_hum = self.calculate_initial_response_time(self.humidity_values, hum_cond)
        rt_co2 = self.calculate_initial_response_time(self.co2_values, co2_cond)
        rt_pm25 = self.calculate_initial_response_time(self.pm25_values, pm25_cond)

        switches = self.calculate_stability_switches()
        avg_active_devices = self.calculate_operational_efficiency()

        print("\n========== SIMULATION EVALUATION ==========")
        print(f"Temperature Compliance: {temperature:.2f}% (Initial Response: {rt_temp} min)")
        print(f"Humidity Compliance:    {humidity:.2f}% (Initial Response: {rt_hum} min)")
        print(f"CO2 Compliance:         {co2:.2f}% (Initial Response: {rt_co2} min)")
        print(f"PM2.5 Compliance:       {pm25:.2f}% (Initial Response: {rt_pm25} min)")
        print(f"Total Energy Consumed:  {total_energy_wh:.2f} Wh ({total_energy_kwh:.2f} kWh)")
        print(f"Stability (Intensity Steps >5%): {switches}")
        print(f"Operational Efficiency (Avg Active Devices): {avg_active_devices:.2f} / 6")
        print(f"Fault Tolerance: {self.fallback_active_minutes}/{self.fault_minutes} fault mins with Exhaust Fan fallback")
        print("===========================================")

        self.generate_graphs()

    def generate_graphs(self):
        os.makedirs("plots", exist_ok=True)
        hours = [t / 60.0 for t in self.time_values]

        # GRAPH 1: Environmental parameters with target thresholds
        fig, axes = plt.subplots(2, 2, figsize=(12, 8))

        parameters = [
            ("Temperature (°C)", self.temperature_values, 22, 25),
            ("Humidity (%)", self.humidity_values, 40, 60),
            ("CO2 (ppm)", self.co2_values, None, 800),
            ("PM2.5 (µg/m³)", self.pm25_values, None, 15),
        ]

        for ax, (label, values, lower, upper) in zip(axes.flatten(), parameters):
            ax.plot(hours, values, label=label, linewidth=1.5)
            if lower is not None:
                ax.axhline(y=lower, color="green", linestyle="--", label="Lower target")
            ax.axhline(y=upper, color="red", linestyle="--", label="Upper target")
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
            plt.plot(hours, values, label=name, linewidth=1.3)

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
        total = 0.0
        for energy in self.energy_values:
            total += energy
            cumulative_energy.append(total / 1000.0)

        plt.figure(figsize=(10, 5))
        plt.plot(hours, cumulative_energy, linewidth=1.8)
        plt.title("Cumulative Energy Consumption")
        plt.xlabel("Simulation Time (Hours)")
        plt.ylabel("Energy Consumption (kWh)")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig("plots/energy_consumption.png", dpi=200)
        plt.close()

        print("\nGraphs saved successfully in the plots folder.")
