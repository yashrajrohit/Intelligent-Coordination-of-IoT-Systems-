#MAIN SIMULATION 
from evaluation import Evaluation
class Simulation:

    def __init__(
        self,
        environment,
        occupancy,
        sensor_manager,
        data_manager,
        device_manager,
        controller):
        self.environment = environment
        self.occupancy = occupancy
        self.sensor_manager = sensor_manager
        self.data_manager = data_manager
        self.device_manager = device_manager
        self.controller = controller
        self.current_time = 0
        self.simulation_duration = 1440
        self.evaluation = Evaluation()  # 24 hours


    def collect_sensor_data(self):

        readings = self.sensor_manager.collect_readings(
            self.environment,
            self.current_time
        )

        for reading in readings:
            self.data_manager.process_reading(reading)



    def run_controller(self):

        status = self.controller.analyse_environment(
            self.current_time
        )

        issues = self.controller.identify_issues(status)

        decisions = self.controller.coordinate_devices(issues)

        return status, issues, decisions


    def update_environment(self):

        devices = self.device_manager.devices

        # 1. Human heat and device heat
        human_heat = self.occupancy.calculate_heat()

        device_heat = (
            devices["air_purifier"].get_heat_generation()
            + devices["dehumidifier"].get_heat_generation()
        )

        cooling = devices["hvac"].get_cooling()
        self.environment.update_temperature(
            human_heat,
            device_heat,
            cooling,
            1
        )

        # 2. CO2 generation and ventilation removal
        co2_generation = self.occupancy.calculate_co2()

        ventilation_airflow = devices["ventilation"].get_airflow()

        room_volume = self.environment.volume

        co2_removal = (
            ventilation_airflow
            * self.environment.co2
            / room_volume
        )

        self.environment.update_co2(
            co2_generation,
            co2_removal,
            1
        )


        # 3. Humidity
        moisture_generated = self.occupancy.calculate_moisture()

        moisture_added = devices["humidifier"].get_moisture_addition()
        moisture_removed = devices["dehumidifier"].get_moisture_removal()

        self.environment.update_humidity(
            moisture_generated,
            moisture_added,
            moisture_removed,
            1
        )

        # 4. PM2.5
        purifier_removal = devices["air_purifier"].get_pm25_removal()

        self.environment.update_pm25(
            0,
            0,
            purifier_removal,
            0,
            1
        )

            
    #simulation loop
    def run(self):

        for minute in range(self.simulation_duration):

            self.current_time = minute

            # Collect and validate sensor readings
            self.collect_sensor_data()

            # Make device decisions
            status, issues, decisions = self.run_controller()

            # Update room conditions
            self.update_environment()
            # Record metrics for evaluation
            self.evaluation.record(
            self.environment,
            self.device_manager,
            minute)
        # Display final evaluation
        self.evaluation.display_results()
            # Display progress every 60 minutes
        if minute % 60 == 0:

                print(f"\nSimulation Minute: {minute}")
                print("Temperature:", round(self.environment.temperature, 2))
                print("Humidity:", round(self.environment.humidity, 2))
                print("Dehumidifier Intensity:",self.device_manager.devices["dehumidifier"].intensity,"%")
                print("CO2:", round(self.environment.co2, 2))
                print("PM2.5:", round(self.environment.pm25, 2))
                print("HVAC Intensity:",self.device_manager.devices["hvac"].intensity,"%")



