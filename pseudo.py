import numpy as np

rng = np.random.default_rng(42)

# Simulation settings
time = np.arange(0, 60, 1)

humidity = 35
humidifier_on = False

humidity_values = []
device_status = []

# Simulation loop
for t in time:

    if humidity < 45:
        humidifier_on = True

    elif humidity >= 55:
        humidifier_on = False

    if humidifier_on:
        humidity += 0.8

    else:
        humidity -= 0.2

    # Sensor noise
    humidity += rng.normal(0, 0.15)

    # Keep humidity realistic
    humidity = np.clip(humidity, 0, 100)

    humidity_values.append(humidity)
    device_status.append(humidifier_on)

print(humidity_values)

import matplotlib.pyplot as plt

plt.figure(figsize=(12, 5))

plt.plot(time, humidity_values)

plt.axhline(45, linestyle="--", label="Turn ON")
plt.axhline(55, linestyle="--", label="Turn OFF")

plt.xlabel("Time (minutes)")
plt.ylabel("Humidity (%)")

plt.title("Humidifier Simulation")

plt.legend()
plt.grid()

plt.show()