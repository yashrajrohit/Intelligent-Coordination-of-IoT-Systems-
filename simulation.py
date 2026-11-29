"""
MAIN SIMULATION - Orchestrates the 24-hour (1440-minute) closed-loop simulation,
including dynamic Task C scenarios (occupancy spike, outdoor shifts, PM2.5 spike,
and temporary device unavailability).
"""
from evaluation import Evaluation


class Simulation:

    def __init__(
        self,
        environment,
        occupancy,
        sensor_manager,
        data_manager,
        device_manager,
        controller
    ):
        self.environment = environment
        self.occupancy = occupancy
        self.sensor_manager = sensor_manager
        self.data_manager = data_manager
        self.device_manager = device_manager
        self.controller = controller
        self.current_time = 0
        self.simulation_duration = 1440  # 24 hours in 1-minute timesteps
        self.evaluation = Evaluation()

    def apply_dynamic_scenarios(self, minute):
        """Inject dynamic disturbances (Task C) across the 24-hour simulation."""
        # 1. Occupancy spike (Hours 6-9: 8 -> 14 people) & low evening occupancy (Hours 19-21: 2 people)
        if minute == 360:
            self.occupancy.update_occupancy(14)
            self.environment.people = 14
            print("[Minute 360 | 06:00] Dynamic Event: Occupancy increased to 14 people.")
        elif minute == 540:
            self.occupancy.update_occupancy(8)
            self.environment.people = 8
            print("[Minute 540 | 09:00] Dynamic Event: Occupancy returned to 8 people.")
        elif minute == 1140:
            self.occupancy.update_occupancy(2)
            self.environment.people = 2
            self.environment.outdoor_temperature = 18.0
            self.environment.outdoor_humidity = 45.0
            print("[Minute 1140 | 19:00] Dynamic Event: Occupancy dropped to 2; cool outdoor air (18 C).")
        elif minute == 1260:
            self.occupancy.update_occupancy(8)
            self.environment.people = 8
            self.environment.outdoor_temperature = 22.0
            self.environment.outdoor_humidity = 48.0
            print("[Minute 1260 | 21:00] Dynamic Event: Occupancy returned to 8; outdoor temp 22 C.")

        # 2. Afternoon outdoor shift & sudden PM2.5 pollution spike (Hours 11-13)
        if minute == 660:
            self.environment.outdoor_temperature = 27.0
            self.environment.outdoor_humidity = 46.0
            self.environment.outdoor_pm25_inflow = 16.0
            print("[Minute 660 | 11:00] Dynamic Event: Outdoor heat (27 C) and PM2.5 spike (+16 ug/m3/h).")
        elif minute == 780:
            self.environment.outdoor_pm25_inflow = 0.0
            self.environment.outdoor_temperature = 23.0
            self.environment.outdoor_humidity = 48.0
            print("[Minute 780 | 13:00] Dynamic Event: PM2.5 inflow cleared; outdoor temp 23 C.")

        # 3. Device unavailability fault (Hours 16-17: Ventilation offline for 60 min)
        if minute == 960:
            self.device_manager.devices["ventilation"].is_available = False
            print("[Minute 960 | 16:00] Fault Event: Ventilation became unavailable (Exhaust Fan fallback).")
        elif minute == 1020:
            self.device_manager.devices["ventilation"].is_available = True
            print("[Minute 1020 | 17:00] Recovery Event: Ventilation restored.")

    def collect_sensor_data(self):
        readings = self.sensor_manager.collect_readings(
            self.environment,
            self.current_time
        )
        for reading in readings:
            self.data_manager.process_reading(reading)

    def run_controller(self):
        status = self.controller.analyse_environment(self.current_time)
        issues = self.controller.identify_issues(status)
        decisions = self.controller.coordinate_devices(issues)
        return status, issues, decisions

    def step_devices(self):
        for device in self.device_manager.devices.values():
            device.step(dt_minutes=1)

    def update_environment(self):
        devices = self.device_manager.devices

        # 1. Total fresh-air / exhaust exchange and its secondary thermal & moisture effects
        total_airflow = (
            devices["ventilation"].get_airflow()
            + devices["exhaust_fan"].get_air_removal()
        )
        vent_heat, vent_moisture = self.environment.calculate_ventilation_effects(
            total_airflow
        )

        # 2. Temperature (human heat + device waste heat + HVAC + ventilation exchange)
        human_heat = self.occupancy.calculate_heat()
        device_heat = (
            devices["air_purifier"].get_heat_generation()
            + devices["dehumidifier"].get_heat_generation()
        )
        cooling = devices["hvac"].get_cooling()
        heating = devices["hvac"].get_heating()
        self.environment.update_temperature(
            human_heat,
            device_heat,
            cooling,
            1,
            heating_hvac=heating,
            ventilation_heat=vent_heat
        )

        # 3. CO2 generation and fresh-air dilution removal
        co2_generation = self.occupancy.calculate_co2()
        co2_removal = (
            total_airflow
            * max(0.0, self.environment.co2 - self.environment.outdoor_co2)
            / 1000.0
        )
        self.environment.update_co2(co2_generation, co2_removal, 1)

        # 4. Humidity
        moisture_generated = self.occupancy.calculate_moisture()
        moisture_added = devices["humidifier"].get_moisture_addition()
        moisture_removed = devices["dehumidifier"].get_moisture_removal()
        self.environment.update_humidity(
            moisture_generated,
            moisture_added,
            moisture_removed,
            1,
            ventilation_moisture_gph=vent_moisture
        )

        # 5. PM2.5
        purifier_removal = devices["air_purifier"].get_pm25_removal()
        self.environment.update_pm25(
            self.environment.outdoor_pm25_inflow,
            0,
            purifier_removal,
            0,
            1
        )

    def run(self):
        self.environment.display_initial_state()

        for minute in range(self.simulation_duration):
            self.current_time = minute

            # Inject dynamic events (occupancy, outdoor shifts, PM2.5 spike, fault)
            self.apply_dynamic_scenarios(minute)

            # Collect and validate sensor readings
            self.collect_sensor_data()

            # Make device decisions & advance device ramp toward target
            self.run_controller()
            self.step_devices()

            # Update room physics
            self.update_environment()

            # Record metrics for evaluation
            self.evaluation.record(
                self.environment,
                self.device_manager,
                minute
            )

            # Display periodic progress every 180 minutes (3 hours)
            if minute % 180 == 0:
                print(
                    f"[Hour {minute // 60:02d}] "
                    f"T={self.environment.temperature:.2f}C | "
                    f"RH={self.environment.humidity:.2f}% | "
                    f"CO2={self.environment.co2:.1f}ppm | "
                    f"PM2.5={self.environment.pm25:.2f}ug/m3 | "
                    f"Power={self.device_manager.get_total_energy():.1f}W"
                )

        self.evaluation.display_results()
