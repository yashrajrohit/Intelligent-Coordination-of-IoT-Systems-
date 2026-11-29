# Intelligent Coordination of IoT Systems

A Python-based simulation of an intelligent IoT coordination system that monitors indoor environmental conditions and coordinates multiple devices to maintain a comfortable and healthy indoor environment while minimising energy consumption and unnecessary device cycling.

---

## 1. Project Overview

**Praan** is a centralised closed-loop IoT coordination system designed to monitor and manage indoor environmental parameters through asynchronous sensor data, validation, hysteresis-assisted rule logic, and mathematical grid-search optimisation.

The system continuously monitors:
- **Temperature** (°C)
- **Relative Humidity** (%)
- **Carbon Dioxide (CO₂)** concentration (ppm)
- **Particulate Matter (PM2.5)** (µg/m³)

Based on validated sensor readings, a central controller identifies environmental violations, accounts for cross-device secondary effects (waste heat, airflow thermal/moisture exchange), handles device faults with fallbacks, and selects optimal operating intensities across six IoT devices.

---

## 2. Project Objectives

- Simulate an indoor IoT environment with realistic physical coupling.
- Collect asynchronous, noisy readings from multiple environmental sensors.
- Validate sensor readings and reject out-of-range or stale data.
- Coordinate multiple devices through a central controller without conflicting actions.
- Optimise device operating intensities using grid search over energy, target violations, and switching cost.
- Simulate dynamic 24-hour disturbances (occupancy spikes, outdoor shifts, PM2.5 spikes, and device unavailability).
- Evaluate system performance across compliance, energy efficiency, response time, stability, operational efficiency, and fault tolerance.

---

## 3. System Architecture

The system follows a **centralised closed-loop control architecture**:

```text
          Environmental Sensors (1 / 2 / 3 min intervals + noise)
                    |
                    v
              Sensor Manager
                    |
                    v
               Data Manager
          (Range Bounds & max_age Filtering)
                    |
                    v
             Central Controller
          (Hysteresis + Cross-Device Coupling + Fault Fallback)
                    |
                    v
                Optimizer
          (Physics Prediction + Grid Search Cost Minimization)
                    |
                    v
               Device Manager
          (6 IoT Devices + response_time Ramping)
                    |
                    v
              Room Environment
          (Heat, Moisture, CO2, PM2.5 + Outdoor Coupling)
                    |
                    +------ Feedback Loop (1-min timestep)
```

### Main Components

| File / Component | Responsibility |
| :--- | :--- |
| [environment.py](environment.py) | Models the `144 m³` room and updates Temperature, Humidity, CO₂, PM2.5, and ventilation air-exchange effects. |
| [occupancy.py](occupancy.py) | Models occupant heat (`100 W/person`), moisture (`50 g/h/person`), and CO₂ (`18 L/h/person`) generation. |
| [sensor.py](sensor.py) / [sensor_manager.py](sensor_manager.py) | Simulates 4 environmental sensors with staggered reporting intervals (`1, 1, 2, 3` min) and `±0.5` uniform noise. |
| [data_manager.py](data_manager.py) | Validates physical ranges and enforces `max_age` freshness (`2, 2, 4, 6` min) before readings reach the controller. |
| [controller.py](controller.py) | Applies hysteresis bands, coordinates devices sequentially to account for secondary loads, and activates fallbacks on device faults. |
| [optimizer.py](optimizer.py) | Evaluates `0%–100%` intensities (in `10%` steps) against physics predictions, energy cost, violation penalty, and switching cost. |
| [devices.py](devices.py) / [device_manager.py](device_manager.py) | Models all 6 devices (`BaseDevice` ramping via `response_time`, availability flags, power, and heat generation). |
| [simulation.py](simulation.py) | Runs the `1440`-minute (24-hour) loop and injects dynamic Task C disturbances. |
| [evaluation.py](evaluation.py) | Computes compliance, energy, response time, stability, operational efficiency, fault tolerance, and generates `plots/`. |
| [main.py](main.py) | Entry point wiring all components and launching the simulation. |

---

## 4. Controlled Devices

| Device | Primary Function | Max Capacity | Max Power | Secondary Effects & Response Time |
| :--- | :--- | :--- | :--- | :--- |
| **HVAC** | Controls room temperature (Cooling & Heating) | `3000 W` | `1200 W` | High energy draw; `10 min` response |
| **Ventilation** | Fresh-air exchange to reduce CO₂ | `500 m³/h` | `300 W` | Transfers outdoor heat & moisture; `5 min` response |
| **Air Purifier** | Reduces PM2.5 concentration | `20 µg/m³/h` | `200 W` | Generates up to `50 W` heat; `5 min` response |
| **Dehumidifier** | Reduces relative humidity | `500 g/h` | `500 W` | Generates up to `150 W` heat; `8 min` response |
| **Humidifier** | Increases relative humidity | `400 g/h` | `300 W` | Adds moisture; `8 min` response |
| **Exhaust Fan** | Stale air extraction / backup ventilation | `500 m³/h` | `250 W` | Assists CO₂/humidity during peak load or faults; `3 min` response |

Each device ramps smoothly toward its `target_intensity` according to its `response_time` (`100 / response_time` % per minute).

---

## 5. Environmental Target Conditions

| Parameter | Target Range | Hysteresis Latch (ON / OFF) |
| :--- | :--- | :--- |
| **Temperature** | `22–25°C` | Cool `> 24.6°C` until `≤ 23.6°C`; Heat `< 22.3°C` until `≥ 23.1°C` |
| **Relative Humidity** | `40–60%` | Dehumidify `> 58.5%` until `≤ 54.0%`; Humidify `< 41.5%` until `≥ 46.0%` |
| **CO₂** | `< 800 ppm` | Ventilate `> 770 ppm` until `≤ 700 ppm` |
| **PM2.5** | `< 15 µg/m³` | Purify `> 14.0 µg/m³` until `≤ 11.5 µg/m³` |

---

## 6. Optimisation Approach

For each active issue, `Optimizer` performs a grid search over discrete intensities $u \in \{0, 10, 20, \dots, 100\}\%$ and selects the intensity minimising the combined cost:

$$J(u) = \alpha E(u) + \beta V(u) + \gamma |u - u_{\text{prev}}|$$

Where:
- **$J(u)$**: Total estimated cost for candidate intensity $u$
- **$E(u)$**: Estimated energy consumption over the step ($\text{Wh}$)
- **$V(u)$**: Predicted threshold violation after the step
- **$|u - u_{\text{prev}}|$**: Intensity switching penalty ($\gamma = 0.5$ for HVAC/Ventilation, $0.05$ for others) to prevent chattering
- **Weighting factors**: $\alpha = 1.0$, with $\beta = 2000$ (Humidity), $\beta = 1000$ (Temperature), $\beta = 500$ (PM2.5), and $\beta = 10$ (CO₂)

### Sequential Cross-Device Coordination
To prevent devices from working against each other:
1. **Default-OFF & Mutual Exclusion**: All devices default to `0%` unless required; `high_humidity` and `low_humidity` (and `high_temperature` and `low_temperature`) are mutually exclusive.
2. **Causal Ordering**: `Controller` plans **Ventilation / Exhaust Fan** and **Air Purifier** and **Dehumidifier / Humidifier** *before* **HVAC**, passing the current step's planned waste heat (`AirPurifier` + `Dehumidifier`) and ventilation thermal load directly into `find_best_hvac_intensity()`.

---

## 7. Simulation Configuration & Dynamic Scenarios (Task C)

| Parameter | Value |
| :--- | :--- |
| **Room Dimensions / Volume** | `8 m × 6 m × 3 m` (`144 m³`) |
| **Initial Conditions** | `28°C`, `68% RH`, `1200 ppm CO₂`, `30 µg/m³ PM2.5`, `8` occupants |
| **Duration / Timestep** | `24 hours` (`1440` iterations at `1 min` per step) |

To test **Dynamic Adaptation**, `Simulation.apply_dynamic_scenarios()` injects four real-world disturbances during the 24-hour run:
- **06:00–09:00 (`360–540` min)**: Sudden occupancy spike (`8 → 14` people, doubling heat, moisture, and CO₂ load).
- **11:00–13:00 (`660–780` min)**: Afternoon outdoor warming (`27°C`, `46% RH`) + outdoor PM2.5 spike (`+16 µg/m³/h`).
- **16:00–17:00 (`960–1020` min)**: **Ventilation fault** (`is_available = False` for 60 minutes), testing fault-tolerant **Exhaust Fan** fallback.
- **19:00–21:00 (`1140–1260` min)**: Low occupancy (`2` people) + cool dry outdoor air (`18°C`, `45% RH`), triggering reduced ventilation and **Humidifier** activation.

Run the simulation locally with:

```bash
python main.py
```

---

## 8. Sensor Validation and Reliability

Before sensor values reach the controller, `DataManager` enforces:
- **Physical range bounds**: Temperature `[-10, 60]°C`, Humidity `[0, 100]%`, CO₂ `[0, 10000] ppm`, PM2.5 `[0, 1000] µg/m³`.
- **Freshness (`max_age`) checks**: Temperature `2 min`, Humidity `2 min`, CO₂ `4 min`, PM2.5 `6 min`.
- **Stale fallback**: If a reading expires or is missing, `Controller.analyse_environment()` retains the last validated value (`last_status`) so transient dropouts do not halt control.

---

## 9. Evaluation Results & Visualisations

Measured output from the 24-hour simulation (`1440` minutes):

| Evaluation Metric | Result |
| :--- | :--- |
| **Temperature Compliance (`22–25°C`)** | **97.78%** (Initial response: `32 min`) |
| **Humidity Compliance (`40–60%`)** | **99.72%** (Initial response: `4 min`) |
| **CO₂ Compliance (`< 800 ppm`)** | **98.89%** (Initial response: `16 min`) |
| **PM2.5 Compliance (`< 15 µg/m³`)** | **96.11%** (Initial response: `47 min`) |
| **Energy Efficiency (Total Energy)** | **13,487.88 Wh (`13.49 kWh`)** |
| **System Stability (Intensity Steps > 5%)** | **217** across 24 hours |
| **Operational Efficiency (Avg Active Devices)** | **1.96 / 6** devices active per minute |
| **Fault Tolerance** | **60 / 60 fault minutes** covered via Exhaust Fan fallback |

### Generated Plots (`plots/`)

1. **Environmental Parameters Over Time** – Shows initial pulldown plus smooth containment of the occupancy spike (6–9 h), PM2.5/outdoor spike (11–13 h), ventilation fault (16–17 h), and cool evening shift (19–21 h).
   ![Environmental Parameters Over Time](plots/environmental_parameters.png)
2. **Device Operating Levels** – Shows gradual response-time ramping, Exhaust Fan backup during peak occupancy and the 16:00 fault, and low-chatter operation.
   ![Device Operating Levels](plots/device_operating_levels.png)
3. **Cumulative Energy Consumption** – Reaches `13.49 kWh` over 24 hours, with steeper slopes only during initial pulldown and the 11:00–13:00 outdoor heat/PM2.5 spike.
   ![Cumulative Energy Consumption](plots/energy_consumption.png)

---

## 10. Trade-off Analysis

1. **CO₂ Ventilation vs. Temperature & Humidity (Task B Scenario)**:
   - Fresh-air ventilation lowers CO₂, **but** simultaneously exchanges sensible heat (`0.335 × airflow × (T_out - T_in)`) and moisture (`airflow × (ρ_out - ρ_in)`) with the outdoors.
   - When outdoor air is warm (`27°C` at 11:00), ventilation adds heat, so the controller increases **HVAC** intensity (`50%`) to compensate rather than sacrificing indoor air quality. When outdoor air is cool and dry (`18°C`, `45% RH` at 19:00), the controller throttles ventilation down (`20%`) and engages the **Humidifier** (`30–40%`) instead of running full airflow that would over-cool and over-dry the room.
2. **Device Secondary Heat vs. HVAC Cooling**:
   - Running the **Dehumidifier** (`150 W` heat) and **Air Purifier** (`50 W` heat) warms the room. Evaluating HVAC *after* humidity and PM2.5 planning lets HVAC anticipate that heat immediately instead of reacting one cycle late.
3. **Immediate Corrections vs. Long-Term Efficiency**:
   - Large threshold violations dominate the cost function via $\beta V(u)$, driving `80–100%` intensity during initial pulldown or sudden spikes (`06:00`, `11:00`). Once inside the hysteresis band, devices drop to `0%` or minimal maintenance intensity (`20%`), reducing energy use to `13.49 kWh` and avoiding rapid `0% ↔ 100%` cycling.

---

## 11. Balancing Conflicting Evaluation Metrics

| Metric Conflict | Design Balance in Praan |
| :--- | :--- |
| **Threshold Compliance vs. Energy Efficiency** | Hysteresis bands (`23.6–24.6°C`, `54.0–58.5%`, `700–770 ppm`, `11.5–14.0 µg/m³`) keep parameters safely inside target limits without running devices continuously near hard boundaries. |
| **Response Time vs. System Stability** | High $\beta$ weights give fast pulldown (`4–47 min`), while `response_time` ramping (`3–10 min`) and switching penalties ($\gamma |u - u_{\text{prev}}|$) prevent overshoot and actuator chatter (`217` steps over `1440` min). |
| **Operational Efficiency vs. Fault Tolerance** | `ExhaustFan` remains idle (`0%`) during normal occupancy, avoiding wasted energy, and activates automatically only when `Ventilation` saturates (peak occupancy `06:00–09:00`) or fails (`16:00–17:00`). |

---

## 12. Scaling to 100 Independent Rooms (Architecture Trade-offs)

If the system scales from 1 room to **100 independent rooms** sharing building infrastructure and a capped electrical power budget:

| Architecture | Pros | Cons |
| :--- | :--- | :--- |
| **Single Central Controller** | Global optimality across all rooms and shared power limits. | Single point of failure, high network bandwidth (`600+` devices, `400+` sensors/min), and combinatorial optimisation explosion. |
| **Fully Decentralised (Local Only)** | Fast local response, fault-isolated per room, scales linearly. | Cannot enforce building-wide power caps or coordinate shared chillers/AHUs; rooms compete for limited energy. |
| **Hierarchical Coordination (Recommended)** | Combines fast per-room control with global resource arbitration and resilience if the building link drops. | Slightly higher design complexity (two-tier protocol). |

**Recommended Hierarchical Design**:
- **Tier 1 — Local Room Controllers**: Each room runs the existing `SensorManager → DataManager → Controller → Optimizer` loop locally for sub-minute closed-loop control, sensor filtering, and local fault fallback.
- **Tier 2 — Central Building Coordinator**: Allocates dynamic power budgets ($P_{\text{max}, r}$) and shared HVAC/ventilation plant capacity across the 100 rooms based on each room's occupancy, priority tier, and current violation severity ($\beta V$), ensuring total building draw never exceeds grid/backup limits.

---

## 13. Current Limitations & Future Work

- Simulation-only prototype (no physical MQTT/BACnet hardware drivers; sensor noise and disturbances are synthetic).
- Single-step lookahead grid search rather than multi-horizon Model Predictive Control (MPC).
- Simplified single-zone well-mixed air assumption without wall thermal mass stratification or explicit humidifier particulate side-effects.
- Future work includes multi-step MPC, adaptive online learning of room thermal/moisture parameters, and a multi-room hierarchical simulator.
