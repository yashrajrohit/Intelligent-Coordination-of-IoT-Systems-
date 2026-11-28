import optimizer
print(optimizer.__file__)
import optimizer
import inspect
print(inspect.signature(optimizer.Optimizer.find_best_hvac_intensity))
from environment import Environment
from occupancy import Occupancy
from device_manager import DeviceManager
from data_manager import DataManager
from optimizer import Optimizer
from controller import Controller
from sensor_manager import SensorManager
from simulation import Simulation
import inspect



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

# Create simulation
simulation = Simulation(
    environment,
    occupancy,
    sensor_manager,
    data_manager,
    device_manager,
    controller
)

# Run simulation
simulation.run()