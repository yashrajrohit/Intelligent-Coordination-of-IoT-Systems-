"""
Mathematical grid-search optimiser for device intensity selection and trade-off management.
"""
import math


class Optimizer:

    def __init__(self):
        self.intensity_options = range(0, 101, 10)

    def calculate_cost(self, energy, violation, alpha=1.0, beta=100.0, switch_penalty=0.0):
        return (alpha * energy) + (beta * violation) + switch_penalty

    def calculate_excess_co2(self, environment):
        current_co2 = environment.co2
        target_co2 = 800
        room_volume_litres = environment.volume * 1000
        excess_co2 = (current_co2 - target_co2) * room_volume_litres / 1_000_000
        return max(0, excess_co2)

    def calculate_required_airflow(self, environment, target_co2=800, outdoor_co2=420, correction_time=1):
        current_co2 = environment.co2
        room_volume = environment.volume

        if current_co2 <= target_co2:
            return 0
        if outdoor_co2 >= target_co2:
            return None

        return (room_volume / correction_time) * math.log(
            (current_co2 - outdoor_co2) / (target_co2 - outdoor_co2)
        )

    # ---------------- CO2 / VENTILATION OPTIMISER ----------------

    def predict_co2(self, environment, occupancy, airflow, outdoor_co2=420, duration=1):
        """Predict CO2 concentration (ppm) after `duration` hours of airflow (m3/h)."""
        current_co2 = environment.co2
        room_volume = environment.volume

        co2_generation = occupancy.calculate_co2() / 1000.0  # m3/hour
        generation = (co2_generation / room_volume) * 1_000_000  # ppm * m3/hour? -> ppm/h * volume

        if airflow <= 0:
            return current_co2 + generation * duration

        decay = math.exp(-(airflow * duration) / room_volume)
        predicted_co2 = (
            outdoor_co2
            + (current_co2 - outdoor_co2) * decay
            + (co2_generation * 1_000_000 / airflow) * (1 - decay)
        )
        return predicted_co2

    def find_best_ventilation_intensity(
        self,
        ventilation,
        environment,
        occupancy,
        target_co2=780,
        duration=1,
        outdoor_co2=420,
        switch_weight=0.5
    ):
        if not ventilation.is_available:
            return 0, float("inf")

        best_intensity = 0
        lowest_cost = float("inf")
        horizon_hours = duration / 60.0

        for intensity in self.intensity_options:
            airflow = ventilation.max_airflow * intensity / 100.0
            predicted_co2 = self.predict_co2(
                environment,
                occupancy,
                airflow,
                outdoor_co2=outdoor_co2,
                duration=horizon_hours
            )

            energy_wh = (ventilation.max_power * intensity / 100.0) * horizon_hours
            violation = max(0.0, predicted_co2 - target_co2)
            switch_penalty = switch_weight * abs(intensity - ventilation.target_intensity)

            cost = self.calculate_cost(
                energy_wh,
                violation,
                alpha=1.0,
                beta=10.0,
                switch_penalty=switch_penalty
            )

            if cost < lowest_cost:
                lowest_cost = cost
                best_intensity = intensity

        return best_intensity, lowest_cost

    # ---------------- PM2.5 / AIR PURIFIER OPTIMISER ----------------

    def predict_pm25(
        self,
        environment,
        purifier,
        intensity,
        outdoor_inflow=0,
        indoor_generation=0,
        duration=1
    ):
        """Predict PM2.5 (ug/m3) after `duration` minutes."""
        current_pm25 = environment.pm25
        removal = purifier.maximum_capacity * intensity / 100.0
        net_change = (outdoor_inflow + indoor_generation - removal) * (duration / 60.0)
        return max(0.0, current_pm25 + net_change)

    def find_best_purifier_intensity(
        self,
        purifier,
        environment,
        target_pm25=14.5,
        duration=1,
        outdoor_inflow=0,
        indoor_generation=0,
        switch_weight=0.05
    ):
        if not purifier.is_available:
            return 0, float("inf")

        best_intensity = 0
        lowest_cost = float("inf")

        for intensity in self.intensity_options:
            predicted_pm25 = self.predict_pm25(
                environment,
                purifier,
                intensity,
                outdoor_inflow=outdoor_inflow,
                indoor_generation=indoor_generation,
                duration=duration
            )

            energy_wh = (purifier.max_power * intensity / 100.0) * (duration / 60.0)
            violation = max(0.0, predicted_pm25 - target_pm25)
            switch_penalty = switch_weight * abs(intensity - purifier.target_intensity)

            cost = self.calculate_cost(
                energy_wh,
                violation,
                alpha=1.0,
                beta=500.0,
                switch_penalty=switch_penalty
            )

            if cost < lowest_cost:
                lowest_cost = cost
                best_intensity = intensity

        return best_intensity, lowest_cost

    # ---------------- TEMPERATURE / HVAC OPTIMISER ----------------

    def predict_temperature(
        self,
        environment,
        hvac,
        intensity,
        human_heat,
        device_heat,
        duration=1,
        mode="cooling",
        ventilation_heat=0.0
    ):
        """Predict room temperature (°C) after `duration` minutes."""
        current_temperature = environment.temperature
        if mode == "heating":
            hvac_effect = hvac.max_heating * intensity / 100.0
            net_heat = human_heat + device_heat + ventilation_heat + hvac_effect
        else:
            hvac_cooling = hvac.max_cooling * intensity / 100.0
            net_heat = human_heat + device_heat + ventilation_heat - hvac_cooling

        duration_seconds = duration * 60.0
        thermal_capacity = environment.volume * 1.2 * 1005 * 10.0
        temperature_change = (net_heat * duration_seconds) / thermal_capacity
        return current_temperature + temperature_change

    def find_best_hvac_intensity(
        self,
        hvac,
        environment,
        human_heat,
        device_heat,
        target_min=22.0,
        target_max=25.0,
        duration=1,
        mode="cooling",
        ventilation_heat=0.0,
        switch_weight=0.5
    ):
        if not hvac.is_available:
            return 0, float("inf")

        best_intensity = 0
        lowest_cost = float("inf")

        for intensity in self.intensity_options:
            predicted_temperature = self.predict_temperature(
                environment,
                hvac,
                intensity,
                human_heat,
                device_heat,
                duration=duration,
                mode=mode,
                ventilation_heat=ventilation_heat
            )

            energy_wh = (hvac.max_power * intensity / 100.0) * (duration / 60.0)
            violation = max(
                0.0,
                target_min - predicted_temperature,
                predicted_temperature - target_max
            )
            switch_penalty = switch_weight * abs(intensity - hvac.target_intensity)

            cost = self.calculate_cost(
                energy_wh,
                violation,
                alpha=1.0,
                beta=1000.0,
                switch_penalty=switch_penalty
            )

            if cost < lowest_cost:
                lowest_cost = cost
                best_intensity = intensity

        return best_intensity, lowest_cost

    # ---------------- HUMIDITY / DEHUMIDIFIER & HUMIDIFIER OPTIMISER ----------------

    def predict_humidity(
        self,
        environment,
        moisture_generated,
        moisture_added,
        moisture_removed,
        duration=1
    ):
        """Predict relative humidity (%) after `duration` minutes."""
        temperature = environment.temperature
        humidity = environment.humidity
        volume = environment.volume

        saturation_pressure = 610.94 * math.exp(
            (17.625 * temperature) / (temperature + 243.04)
        )

        vapour_density = (
            (humidity / 100.0)
            * saturation_pressure
            / (461.5 * (temperature + 273.15))
            * 1000.0
        )

        moisture_mass = vapour_density * volume
        net_moisture_gph = moisture_generated + moisture_added - moisture_removed
        moisture_mass = max(0.0, moisture_mass + net_moisture_gph * (duration / 60.0))

        new_density = moisture_mass / volume
        predicted_humidity = (
            new_density
            * 461.5
            * (temperature + 273.15)
            / (saturation_pressure * 1000.0)
        ) * 100.0

        return max(0.0, min(100.0, predicted_humidity))

    def find_best_dehumidifier_intensity(
        self,
        dehumidifier,
        environment,
        occupancy,
        target_min=40.0,
        target_max=58.5,
        duration=1,
        extra_moisture_gph=0.0,
        switch_weight=0.05
    ):
        if not dehumidifier.is_available:
            return 0, float("inf")

        best_intensity = 0
        lowest_cost = float("inf")
        moisture_generated = occupancy.calculate_moisture() + extra_moisture_gph

        for intensity in self.intensity_options:
            moisture_removed = dehumidifier.max_moisture_removal * intensity / 100.0
            predicted_humidity = self.predict_humidity(
                environment,
                moisture_generated=moisture_generated,
                moisture_added=0.0,
                moisture_removed=moisture_removed,
                duration=duration
            )

            violation = max(
                0.0,
                target_min - predicted_humidity,
                predicted_humidity - target_max
            )

            energy_wh = (dehumidifier.max_power * intensity / 100.0) * (duration / 60.0)
            switch_penalty = switch_weight * abs(intensity - dehumidifier.target_intensity)

            cost = self.calculate_cost(
                energy_wh,
                violation,
                alpha=1.0,
                beta=2000.0,
                switch_penalty=switch_penalty
            )

            if cost < lowest_cost:
                lowest_cost = cost
                best_intensity = intensity

        return best_intensity, lowest_cost

    def find_best_humidifier_intensity(
        self,
        humidifier,
        environment,
        occupancy,
        target_min=42.0,
        target_max=60.0,
        duration=1,
        extra_moisture_gph=0.0,
        switch_weight=0.05
    ):
        if not humidifier.is_available:
            return 0, float("inf")

        best_intensity = 0
        lowest_cost = float("inf")
        moisture_generated = occupancy.calculate_moisture() + extra_moisture_gph

        for intensity in self.intensity_options:
            moisture_added = humidifier.max_moisture_addition * intensity / 100.0
            predicted_humidity = self.predict_humidity(
                environment,
                moisture_generated=moisture_generated,
                moisture_added=moisture_added,
                moisture_removed=0.0,
                duration=duration
            )

            violation = max(
                0.0,
                target_min - predicted_humidity,
                predicted_humidity - target_max
            )

            energy_wh = (humidifier.max_power * intensity / 100.0) * (duration / 60.0)
            switch_penalty = switch_weight * abs(intensity - humidifier.target_intensity)

            cost = self.calculate_cost(
                energy_wh,
                violation,
                alpha=1.0,
                beta=2000.0,
                switch_penalty=switch_penalty
            )

            if cost < lowest_cost:
                lowest_cost = cost
                best_intensity = intensity

        return best_intensity, lowest_cost
