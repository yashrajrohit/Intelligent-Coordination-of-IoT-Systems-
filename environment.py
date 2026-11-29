"""
ENVIRONMENT - Models the enclosed indoor room (3 m x 6 m x 8 m = 144 m^3)
and updates Temperature, Relative Humidity, CO2, and PM2.5 per timestep.
"""
import math


class Environment:
    def __init__(self):
        # Room dimensions in meters
        self.height = 3
        self.width = 6
        self.length = 8
        self.volume = self.height * self.width * self.length  # 144 m^3

        # Initial stressed environmental parameters
        self.humidity = 68.0      # Relative humidity (%)
        self.temperature = 28.0   # Celsius
        self.co2 = 1200.0         # ppm
        self.pm25 = 30.0          # ug/m^3
        self.people = 8

        # Outdoor conditions (can change dynamically during simulation)
        self.outdoor_temperature = 22.0
        self.outdoor_humidity = 48.0
        self.outdoor_co2 = 420.0
        self.outdoor_pm25_inflow = 0.0  # ug/m^3 per hour

    def display_initial_state(self):
        print("--INITIAL ENVIRONMENT PARAMETERS AND ROOM OCCUPANCY--")
        print(f"Room Volume: {self.volume} m^3 | Initial Occupancy: {self.people}")
        print(f"Temperature: {self.temperature} C | Humidity: {self.humidity}%")
        print(f"CO2: {self.co2} ppm | PM2.5: {self.pm25} ug/m^3")

    def calculate_vapour_density(self, temperature, humidity):
        """Return water vapour density in g/m^3 for given T (C) and RH (%)."""
        saturation_pressure = 610.94 * math.exp(
            (17.625 * temperature) / (temperature + 243.04)
        )
        return (
            (humidity / 100.0)
            * saturation_pressure
            / (461.5 * (temperature + 273.15))
            * 1000.0
        )

    def calculate_ventilation_effects(self, total_airflow_m3ph):
        """
        Compute secondary thermal (W) and moisture (g/h) exchange caused by
        fresh-air ventilation / exhaust air exchange with the outdoors.
        """
        if total_airflow_m3ph <= 0:
            return 0.0, 0.0

        # Heat exchange: m_dot * Cp * dT = (airflow * 1.2 / 3600) * 1005 * (T_out - T_in)
        ventilation_heat_w = total_airflow_m3ph * 0.335 * (
            self.outdoor_temperature - self.temperature
        )

        # Moisture exchange (g/h): airflow * (rho_out - rho_in)
        rho_out = self.calculate_vapour_density(
            self.outdoor_temperature, self.outdoor_humidity
        )
        rho_in = self.calculate_vapour_density(self.temperature, self.humidity)
        ventilation_moisture_gph = total_airflow_m3ph * (rho_out - rho_in)

        return ventilation_heat_w, ventilation_moisture_gph

    def update_co2(self, generation_lph, removal_lph, dt_minutes):
        room_volume_ltr = self.volume * 1000.0
        net_co2_ltr = (generation_lph - removal_lph) * (dt_minutes / 60.0)
        co2_change = (net_co2_ltr / room_volume_ltr) * 1_000_000.0
        self.co2 = max(self.outdoor_co2, self.co2 + co2_change)

    def update_temperature(
        self,
        human_heat,
        device_heat,
        cooling_hvac,
        dt_minutes,
        heating_hvac=0.0,
        ventilation_heat=0.0
    ):
        net_heat = (
            human_heat
            + device_heat
            + heating_hvac
            + ventilation_heat
            - cooling_hvac
        )
        dt_seconds = dt_minutes * 60.0
        thermal_capacity = self.volume * 1.2 * 1005 * 10.0
        temperature_change = (net_heat * dt_seconds) / thermal_capacity
        self.temperature += temperature_change

    def update_humidity(
        self,
        moisture_generated_gph,
        moisture_added_gph,
        moisture_removed_gph,
        dt_minutes,
        ventilation_moisture_gph=0.0
    ):
        saturation_pressure = 610.94 * math.exp(
            (17.625 * self.temperature) / (self.temperature + 243.04)
        )

        vapour_density = (
            (self.humidity / 100.0)
            * saturation_pressure
            / (461.5 * (self.temperature + 273.15))
            * 1000.0
        )

        moisture_mass = vapour_density * self.volume
        net_moisture = (
            moisture_generated_gph
            + moisture_added_gph
            + ventilation_moisture_gph
            - moisture_removed_gph
        )

        moisture_mass = max(0.0, moisture_mass + net_moisture * (dt_minutes / 60.0))
        new_density = moisture_mass / self.volume

        self.humidity = (
            new_density
            * 461.5
            * (self.temperature + 273.15)
            / (saturation_pressure * 1000.0)
        ) * 100.0

        self.humidity = max(0.0, min(100.0, self.humidity))

    def update_pm25(
        self,
        outdoor_inflow,
        indoor_generation,
        purifier_removal,
        natural_removal,
        dt_minutes
    ):
        net_pm25 = (
            outdoor_inflow
            + indoor_generation
            - purifier_removal
            - natural_removal
        )
        pm25_change = net_pm25 * (dt_minutes / 60.0)
        self.pm25 = max(0.0, self.pm25 + pm25_change)
