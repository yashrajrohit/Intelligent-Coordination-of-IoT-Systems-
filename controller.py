"""
Central Controller: analyses validated sensor readings, identifies threshold
issues with hysteresis to prevent rapid cycling, and coordinates all 6 devices
while accounting for secondary thermal/moisture interactions and device faults.
"""


class Controller:

    def __init__(self, device_manager, data_manager, optimizer, environment, occupancy):
        self.device_manager = device_manager
        self.data_manager = data_manager
        self.optimizer = optimizer
        self.environment = environment
        self.occupancy = occupancy

        # Target environmental boundaries
        self.temperature_min = 22.0
        self.temperature_max = 25.0
        self.humidity_min = 40.0
        self.humidity_max = 60.0
        self.co2_limit = 800.0
        self.pm25_limit = 15.0

        # Active control state (hysteresis latches to avoid oscillation)
        self.active_modes = {
            "high_temperature": False,
            "low_temperature": False,
            "high_humidity": False,
            "low_humidity": False,
            "high_co2": False,
            "high_pm25": False,
        }

        self.last_status = {
            "temperature": environment.temperature,
            "humidity": environment.humidity,
            "co2": environment.co2,
            "pm25": environment.pm25,
        }

    def analyse_environment(self, current_time):
        """Fetch latest valid, non-stale sensor readings (falling back if stale)."""
        environment_status = {}
        for param in ("temperature", "humidity", "co2", "pm25"):
            reading = self.data_manager.get_latest_reading(param, current_time)
            if reading is not None:
                self.last_status[param] = reading
                environment_status[param] = reading
            else:
                environment_status[param] = self.last_status[param]

        return environment_status

    def identify_issues(self, environment_status):
        """Identify active environmental issues using hysteresis bands."""
        temperature = environment_status["temperature"]
        humidity = environment_status["humidity"]
        co2 = environment_status["co2"]
        pm25 = environment_status["pm25"]

        # Temperature hysteresis: cool above 24.6C until <= 23.6C; heat below 22.3C until >= 23.1C
        if temperature > 24.6:
            self.active_modes["high_temperature"] = True
            self.active_modes["low_temperature"] = False
        elif temperature <= 23.6:
            self.active_modes["high_temperature"] = False

        if temperature < 22.3:
            self.active_modes["low_temperature"] = True
            self.active_modes["high_temperature"] = False
        elif temperature >= 23.1:
            self.active_modes["low_temperature"] = False

        # Humidity hysteresis: dehumidify > 58.5% until <= 54.0%; humidify < 41.5% until >= 46.0%
        if humidity > 58.5:
            self.active_modes["high_humidity"] = True
            self.active_modes["low_humidity"] = False
        elif humidity <= 54.0:
            self.active_modes["high_humidity"] = False

        if humidity < 41.5:
            self.active_modes["low_humidity"] = True
            self.active_modes["high_humidity"] = False
        elif humidity >= 46.0:
            self.active_modes["low_humidity"] = False

        # CO2 hysteresis: ventilate > 770 ppm until <= 700 ppm
        if co2 > 770.0:
            self.active_modes["high_co2"] = True
        elif co2 <= 700.0:
            self.active_modes["high_co2"] = False

        # PM2.5 hysteresis: purify > 14.0 ug/m3 until <= 11.5 ug/m3
        if pm25 > 14.0:
            self.active_modes["high_pm25"] = True
        elif pm25 <= 11.5:
            self.active_modes["high_pm25"] = False

        return [issue for issue, active in self.active_modes.items() if active]

    def coordinate_devices(self, issues):
        """
        Coordinate device intensities to resolve active issues while accounting
        for cross-device heat/airflow coupling and unavailable device fallbacks.
        """
        desired_intensity = {
            "air_purifier": 0,
            "ventilation": 0,
            "hvac": 0,
            "dehumidifier": 0,
            "humidifier": 0,
            "exhaust_fan": 0,
        }
        devices = self.device_manager.devices

        # 1. CO2 optimisation (Ventilation + Exhaust Fan boost/fallback)
        if "high_co2" in issues:
            vent_intensity, _ = self.optimizer.find_best_ventilation_intensity(
                devices["ventilation"],
                self.environment,
                self.occupancy,
                target_co2=780.0,
                duration=1,
                outdoor_co2=self.environment.outdoor_co2
            )
            desired_intensity["ventilation"] = vent_intensity

            # Engage exhaust fan if ventilation is unavailable or saturated under heavy load
            planned_airflow = devices["ventilation"].max_airflow * vent_intensity / 100.0
            predicted_co2 = self.optimizer.predict_co2(
                self.environment,
                self.occupancy,
                planned_airflow,
                outdoor_co2=self.environment.outdoor_co2,
                duration=1.0 / 60.0
            )
            if not devices["ventilation"].is_available:
                if devices["exhaust_fan"].is_available:
                    desired_intensity["exhaust_fan"] = 80
            elif vent_intensity >= 90 and predicted_co2 > 780.0:
                if devices["exhaust_fan"].is_available:
                    desired_intensity["exhaust_fan"] = 40
            elif devices["exhaust_fan"].target_intensity > 0 and predicted_co2 > 740.0:
                if devices["exhaust_fan"].is_available:
                    desired_intensity["exhaust_fan"] = devices["exhaust_fan"].target_intensity

        # Estimate airflow secondary thermal and moisture loads from planned ventilation/exhaust
        planned_airflow = (
            devices["ventilation"].max_airflow * desired_intensity["ventilation"] / 100.0
            + devices["exhaust_fan"].max_air_removal * desired_intensity["exhaust_fan"] / 100.0
        )
        vent_heat, vent_moisture = self.environment.calculate_ventilation_effects(planned_airflow)

        # 2. PM2.5 optimisation (Air Purifier)
        if "high_pm25" in issues:
            purifier_intensity, _ = self.optimizer.find_best_purifier_intensity(
                devices["air_purifier"],
                self.environment,
                target_pm25=14.0,
                duration=1,
                outdoor_inflow=self.environment.outdoor_pm25_inflow
            )
            desired_intensity["air_purifier"] = purifier_intensity

        # 3. Humidity optimisation (mutually exclusive Dehumidifier / Humidifier + fallback)
        if "high_humidity" in issues:
            if devices["dehumidifier"].is_available:
                dehum_intensity, _ = self.optimizer.find_best_dehumidifier_intensity(
                    devices["dehumidifier"],
                    self.environment,
                    self.occupancy,
                    target_min=self.humidity_min,
                    target_max=58.0,
                    duration=1,
                    extra_moisture_gph=vent_moisture
                )
                desired_intensity["dehumidifier"] = dehum_intensity
            elif devices["exhaust_fan"].is_available:
                # Fault-tolerance fallback: use exhaust fan for air/moisture extraction
                desired_intensity["exhaust_fan"] = max(desired_intensity["exhaust_fan"], 100)
                planned_airflow = (
                    devices["ventilation"].max_airflow * desired_intensity["ventilation"] / 100.0
                    + devices["exhaust_fan"].max_air_removal * desired_intensity["exhaust_fan"] / 100.0
                )
                vent_heat, _ = self.environment.calculate_ventilation_effects(planned_airflow)

        elif "low_humidity" in issues:
            hum_intensity, _ = self.optimizer.find_best_humidifier_intensity(
                devices["humidifier"],
                self.environment,
                self.occupancy,
                target_min=42.0,
                target_max=self.humidity_max,
                duration=1,
                extra_moisture_gph=vent_moisture
            )
            desired_intensity["humidifier"] = hum_intensity

        # 4. Temperature optimisation (evaluated AFTER purifier, dehumidifier, and ventilation
        #    so HVAC compensates for current-step device waste heat and ventilation thermal load)
        if "high_temperature" in issues or "low_temperature" in issues:
            human_heat = self.occupancy.calculate_heat()
            planned_device_heat = (
                devices["air_purifier"].heat_generation * desired_intensity["air_purifier"] / 100.0
                + devices["dehumidifier"].heat_generation * desired_intensity["dehumidifier"] / 100.0
            )
            mode = "heating" if "low_temperature" in issues else "cooling"
            devices["hvac"].set_mode(mode)

            hvac_intensity, _ = self.optimizer.find_best_hvac_intensity(
                hvac=devices["hvac"],
                environment=self.environment,
                human_heat=human_heat,
                device_heat=planned_device_heat,
                target_min=22.5,
                target_max=24.5,
                duration=1,
                mode=mode,
                ventilation_heat=vent_heat
            )
            desired_intensity["hvac"] = hvac_intensity

        # Apply commands to all devices
        for device_name, intensity in desired_intensity.items():
            self.set_device(device_name, intensity)

        return desired_intensity

    def set_device(self, device_name, intensity):
        device = self.device_manager.devices[device_name]
        if not device.is_available:
            device.operate(0)
            return
        if device.target_intensity != intensity:
            device.operate(intensity)
