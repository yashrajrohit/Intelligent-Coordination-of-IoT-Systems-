from environment import Environment
from occupancy import Occupancy
from device_manager import DeviceManager
from data_manager import DataManager
from optimizer import Optimizer
from controller import Controller
from sensor_manager import SensorManager
from simulation import Simulation


def main():
    # Initialise components
    environment = Environment()
    occupancy = Occupancy()
    device_manager = DeviceManager()
    data_manager = DataManager()
    optimizer = Optimizer()

    controller = Controller(
        device_manager,
        data_manager,
        optimizer,
        environment,
        occupancy
    )

    sensor_manager = SensorManager()

    # Create and run simulation
    simulation = Simulation(
        environment,
        occupancy,
        sensor_manager,
        data_manager,
        device_manager,
        controller
    )

    simulation.run()


if __name__ == "__main__":
    main()
