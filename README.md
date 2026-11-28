# Praan: Intelligent Coordination of IoT Systems

A Python-based simulation of an intelligent IoT coordination system that monitors indoor environmental conditions and coordinates multiple devices to maintain a comfortable and healthy indoor environment while considering energy consumption.

---

## 1. Project Overview

**Praan** is a centralised IoT coordination system designed to monitor and manage indoor environmental parameters through sensor data and intelligent device control.

The system continuously monitors:
- **Temperature** (°C)
- **Relative Humidity** (%)
- **Carbon Dioxide (CO₂)** concentration (ppm)
- **Particulate Matter (PM2.5)** (µg/m³)

Based on sensor readings, a central controller identifies environmental violations and coordinates available devices to improve indoor conditions.

The project uses rule-based decision-making and mathematical optimisation through grid search to select suitable device operating intensities while considering energy consumption and environmental conditions.

---

## 2. Project Objectives

- Simulate an indoor IoT environment.
- Collect readings from multiple environmental sensors.
- Validate sensor readings and identify invalid or stale data.
- Coordinate multiple devices through a central controller.
- Optimise device operating intensities using grid search.
- Consider energy consumption and environmental target violations.
- Simulate environmental changes over 24 hours.
- Evaluate system performance through numerical metrics and visualisations.

---

## 3. System Architecture

The system follows a centralised closed-loop control architecture:

```text
          Environmental Sensors
                    |
                    v
              Sensor Manager
                    |
                    v
               Data Manager
          (Validation & Filtering)
                    |
                    v
             Central Controller
                    |
                    v
                Optimizer
                    |
                    v
               Device Manager
                    |
                    v
             IoT Device Models
                    |
                    v
              Room Environment
                    |
                    +------ Feedback Loop
```

### Main Components

| Component | Responsibility |
| :--- | :--- |
| **Environment** | Simulates indoor environmental conditions |
| **Occupancy** | Models occupant-related heat, CO₂ and moisture generation |
| **Sensors** | Generates environmental sensor readings |
| **Sensor Manager** | Collects readings at configured intervals |
| **Data Manager** | Validates readings and checks data freshness |
| **Controller** | Identifies environmental issues and coordinates devices |
| **Optimizer** | Evaluates candidate device intensities |
| **Device Manager** | Manages device availability and operating states |
| **Simulation** | Runs the complete simulation |
| **Evaluation** | Calculates performance metrics and generates graphs |

---

## 4. Controlled Devices

The simulation models six environmental control devices:

| Device | Primary Function |
| :--- | :--- |
| **HVAC** | Controls room temperature |
| **Ventilation** | Improves air exchange and reduces CO₂ |
| **Air Purifier** | Reduces PM2.5 concentration |
| **Dehumidifier** | Reduces relative humidity |
| **Humidifier** | Increases relative humidity |
| **Exhaust Fan** | Supports air extraction and ventilation |

Each device has operating parameters such as maximum capacity, power consumption, operating intensity and availability.

---

## 5. Environmental Target Conditions

The controller uses the following target conditions:

| Parameter | Target |
| :--- | :--- |
| **Temperature** | 22–25°C |
| **Relative Humidity** | 40–60% |
| **CO₂** | Below 800 ppm |
| **PM2.5** | Below 15 µg/m³ |

The controller evaluates sensor readings against these target conditions and determines appropriate control actions.

---

## 6. Optimisation Approach

The project uses **grid-search-based optimisation**. Candidate device operating intensities are evaluated between `0%` and `100%`, using increments of `10%`.

The optimisation approach considers:
- Estimated energy consumption
- Environmental target violations
- Device operating intensity
- Device availability

A simplified weighted objective is represented as:

$$J(u) = \alpha E(u) + \beta V(u)$$

Where:
- **$J(u)$**: Total estimated cost
- **$E(u)$**: Estimated energy consumption
- **$V(u)$**: Environmental target violation
- **$\alpha$ and $\beta$**: Weighting factors
- **$u$**: Candidate device operating intensity

The optimiser selects the candidate with the lowest estimated cost for the corresponding device-control problem. The current implementation uses individual optimisation routines rather than a fully unified global optimisation across all devices.

---

## 7. Simulation Configuration

The simulation models a single indoor room with the following configuration:

| Parameter | Value |
| :--- | :--- |
| **Room Length** | 8 m |
| **Room Width** | 6 m |
| **Room Height** | 3 m |
| **Room Volume** | 144 m³ |
| **Initial Temperature** | 28°C |
| **Initial Relative Humidity** | 68% |
| **Initial CO₂** | 1200 ppm |
| **Initial PM2.5** | 30 µg/m³ |
| **Initial Occupancy** | 8 people |
| **Simulation Duration** | 24 hours |
| **Simulation Time Step** | 1 minute |
| **Total Iterations** | 1440 |

The simulation runs in Python without requiring physical IoT hardware:

```bash
python main.py
```

---

## 8. Sensor Validation and Reliability

The Data Manager performs validation checks before sensor readings are used by the controller.

These checks include:
- Physical range validation
- Detection of invalid sensor values
- Reading freshness and staleness checks
- Retention of the latest valid readings

Sensors also operate at different reporting intervals to simulate asynchronous data collection.

---

## 9. Evaluation and Visualisation

The evaluation module records environmental conditions and device energy consumption throughout the simulation.

The project generates three visualisations in the `plots/` directory:

1. **Environmental Parameters Over Time** – Tracks temperature, humidity, CO₂ and PM2.5.
   ![Environmental Parameters Over Time](plots/environmental_parameters.png)
2. **Device Operating Levels** – Shows the operating intensity of the simulated devices.
   ![Device Operating Levels](plots/device_operating_levels.png)
3. **Cumulative Energy Consumption** – Shows energy usage throughout the simulation.
   ![Cumulative Energy Consumption](plots/energy_consumption.png)

---

## 10. Current Limitations

The current implementation is a simulation prototype. Its limitations include:
- No physical IoT hardware integration.
- Communication is simulated through Python object interactions and method calls.
- Simplified environmental models.
- No complete daily occupancy schedule.
- No fully unified global optimisation across all devices.
- Limited modelling of outdoor environmental disturbances.
- Device failure recovery is not fully implemented.
- No formal comparison against a baseline controller.

---

## 11. Conclusion

Praan demonstrates a centralised approach to coordinating multiple simulated IoT devices for indoor environmental management.

By combining sensor data collection, validation, rule-based control, grid-search optimisation and simulation-based evaluation, the project provides a foundation for intelligent indoor environmental coordination.
