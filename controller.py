
# Brain of the central control system

class Controller:

    def __init__(
        self, device_manager, data_manager,
        optimizer, environment, occupancy
    ):
        self.device_manager = device_manager
        self.data_manager = data_manager
        self.optimizer = optimizer
        self.environment = environment
        self.occupancy = occupancy

        # Environmental target values
        self.temperature_min = 22
        self.temperature_max = 25
        self.humidity_min = 40
        self.humidity_max = 60
        self.co2_limit = 800
        self.pm25_limit = 15

    def analyse_environment(self, current_time):

        temperature = self.data_manager.get_latest_reading(
            "temperature", current_time
        )
        humidity = self.data_manager.get_latest_reading(
            "humidity", current_time
        )
        co2 = self.data_manager.get_latest_reading(
            "co2", current_time
        )
        pm25 = self.data_manager.get_latest_reading(
            "pm25", current_time
        )

        environment_status = {
            "temperature": temperature,
            "humidity": humidity,
            "co2": co2,
            "pm25": pm25
        }

        return environment_status

    def identify_issues(self, environment_status):

        issues = []

        temperature = environment_status["temperature"]
        humidity = environment_status["humidity"]
        co2 = environment_status["co2"]
        pm25 = environment_status["pm25"]

        if temperature is not None:
            if temperature > self.temperature_max:
                issues.append("high_temperature")
            elif temperature < self.temperature_min:
                issues.append("low_temperature")

        if humidity is not None:
            if humidity > 59.5:
                issues.append("high_humidity")
            elif humidity < self.humidity_min:
                issues.append("low_humidity")

        if co2 is not None and co2 > self.co2_limit:
            issues.append("high_co2")

        if pm25 is not None and pm25 > self.pm25_limit:
            issues.append("high_pm25")

        return issues

    def coordinate_devices(self, issues):

        # All devices are OFF by default
        desired_intensity = {
            "air_purifier": 0,
            "ventilation": 0,
            "hvac": 0,
            "dehumidifier": 0,
            "humidifier": 0,
            "exhaust_fan": 0
        }

            # 1. Temperature optimisation
        if "high_temperature" in issues:

            devices = self.device_manager.devices

            human_heat = self.occupancy.calculate_heat()

            device_heat = (
                devices["air_purifier"].get_heat_generation()
                + devices["dehumidifier"].get_heat_generation()
            )

            intensity, _ = self.optimizer.find_best_hvac_intensity(
                hvac=devices["hvac"],
                environment=self.environment,
                human_heat=human_heat,
                device_heat=device_heat,
                target_min=self.temperature_min,
                target_max=self.temperature_max,
                duration=1
            )

            desired_intensity["hvac"] = intensity

        # 2. Humidity optimisation
        if "high_humidity" in issues:

            intensity, _ = (
                self.optimizer.find_best_dehumidifier_intensity(
                    self.device_manager.devices["dehumidifier"],
                    self.environment,
                    self.occupancy,
                    target_min=self.humidity_min,
                    target_max=58,
                    duration=1
                )
            )

            desired_intensity["dehumidifier"] = intensity

        elif "low_humidity" in issues:

            intensity, _ = (
                self.optimizer.find_best_humidifier_intensity(
                    self.device_manager.devices["humidifier"],
                    self.environment,
                    target_min=self.humidity_min,
                    target_max=self.humidity_max,
                    duration=1
                )
            )

            desired_intensity["humidifier"] = intensity

        # 3. CO2 optimisation
        if "high_co2" in issues:

            intensity, _ = self.optimizer.find_best_ventilation_intensity(
                self.device_manager.devices["ventilation"],
                self.environment,
                self.occupancy,
                target_co2=self.co2_limit,
                duration=1
            )

            desired_intensity["ventilation"] = intensity

        # 4. PM2.5 optimisation
        if "high_pm25" in issues:

            intensity, _ = self.optimizer.find_best_purifier_intensity(
                self.device_manager.devices["air_purifier"],
                self.environment,
                target_pm25=self.pm25_limit,
                duration=1
            )

            desired_intensity["air_purifier"] = intensity

        # Apply decisions to all devices
        for device_name, intensity in desired_intensity.items():
            self.set_device(device_name, intensity)

        return desired_intensity

    def set_device(self, device_name, intensity):

        device = self.device_manager.devices[device_name]

        if not device.is_available:
            print(f"{device_name} is unavailable!")
            return

        # Change intensity only when required
        if device.intensity != intensity:
            device.operate(intensity)
