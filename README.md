# Intelligent Coordination of IoT Systems

A Python simulation that coordinates multiple smart indoor devices together—keeping temperature, humidity, CO₂, and PM2.5 within healthy comfort limits while avoiding wasted energy and constant device cycling.

---

## 1. What This Project Does

In a smart room, devices don't act in isolation. Running a **Dehumidifier** or **Air Purifier** adds heat to the room. Opening **Ventilation** clears out CO₂, **but** brings in outdoor heat and humidity. If every device only looks at its own sensor, they end up fighting each other and burning electricity.

This project simulates a **central brain** that reads sensor data every minute for **24 hours (`1440` minutes)**, checks if readings are valid and fresh, predicts what each device will do, and picks the best combination of device speeds (`0%` to `100%`) so all four indoor conditions stay healthy together.

### Target Indoor Comfort Limits
| Parameter | Target Range | Why It Matters |
| :--- | :--- | :--- |
| **Temperature** | `22–25°C` | Thermal comfort without over-cooling or overheating |
| **Relative Humidity** | `40–60%` | Prevents dry air discomfort and dampness/mold |
| **CO₂** | Below `800 ppm` | Keeps air fresh and prevents drowsiness |
| **PM2.5** | Below `15 µg/m³` | Keeps fine dust/particulate pollution safe |

---

## 2. How the System Works

The system runs a closed feedback loop every simulated minute:

```text
  Room Environment & People
             |
             v
      Sensor Manager         (Reads sensors at 1 / 2 / 3 min intervals with noise)
             |
             v
       Data Manager          (Checks realistic bounds & rejects outdated readings)
             |
             v
    Central Controller       (Detects issues with hysteresis + handles faults)
             |
             v
         Optimizer           (Tests 0%–100% speeds and picks the lowest-cost option)
             |
             v
      Device Manager         (Ramps the 6 IoT devices smoothly using response times)
             |
             +-----> Updates Room Environment (Next Minute)
```

### Project Files
| File | What It Does |
| :--- | :--- |
| [main.py](main.py) | Sets up all components and starts the 24-hour simulation. |
| [environment.py](environment.py) | Models the room (`8 m × 6 m × 3 m = 144 m³`) and updates temperature, humidity, CO₂, PM2.5, and outdoor air exchange. |
| [occupancy.py](occupancy.py) | Calculates how much heat (`100 W`), moisture (`50 g/h`), and CO₂ (`18 L/h`) each person adds to the room. |
| [sensor.py](sensor.py) / [sensor_manager.py](sensor_manager.py) | Simulates 4 sensors reporting at different intervals (`1 min` Temp/Humidity, `2 min` CO₂, `3 min` PM2.5) with small random noise (`±0.5`). |
| [data_manager.py](data_manager.py) | Rejects impossible sensor values and stale readings older than `max_age` (`2, 2, 4, 6` min). |
| [controller.py](controller.py) | Decides which devices should run, prevents conflicting devices from running together, and switches to backup devices on faults. |
| [optimizer.py](optimizer.py) | Runs grid search (`0%` to `100%` in `10%` steps) using physics equations to balance comfort violations against power usage. |
| [devices.py](devices.py) / [device_manager.py](device_manager.py) | Models all 6 devices, including power draw, waste heat, availability, and gradual speed ramping (`response_time`). |
| [simulation.py](simulation.py) | Runs the `1440`-minute loop and triggers realistic daytime events (crowds, outdoor heat, pollution, device fault). |
| [evaluation.py](evaluation.py) | Scores compliance, energy, response time, stability, efficiency, and fault tolerance, and saves the plots in `plots/`. |

---

## 3. The Six Devices Being Coordinated

| Device | Main Job | Max Capacity | Max Power | Side Effects & Response Time |
| :--- | :--- | :--- | :--- | :--- |
| **HVAC** | Cools or heats the room | `3000 W` | `1200 W` | Highest power consumer; `10 min` ramp |
| **Ventilation** | Brings in fresh outdoor air to cut CO₂ | `500 m³/h` | `300 W` | Changes indoor heat & humidity based on outdoor weather; `5 min` ramp |
| **Air Purifier** | Filters out PM2.5 dust | `20 µg/m³/h` | `200 W` | Gives off up to `50 W` of heat; `5 min` ramp |
| **Dehumidifier** | Pulls excess moisture from the air | `500 g/h` | `500 W` | Gives off up to `150 W` of heat; `8 min` ramp |
| **Humidifier** | Adds moisture when air is too dry | `400 g/h` | `300 W` | Helps raise humidity in dry conditions; `8 min` ramp |
| **Exhaust Fan** | Extracts stale air | `500 m³/h` | `250 W` | Acts as backup/boost when Ventilation hits max capacity or fails; `3 min` ramp |

---

## 4. How Smart Decisions & Trade-offs Work

1. **Grid Search Cost Function**:
   For each active issue, the optimiser tests intensities $u \in \{0, 10, 20, \dots, 100\}\%$ and picks the lowest total cost:

   $$J(u) = \alpha E(u) + \beta V(u) + \gamma |u - u_{\text{prev}}|$$

   - $E(u)$: Energy used ($\text{Wh}$)
   - $V(u)$: How far the predicted condition still is from the target range
   - $|u - u_{\text{prev}}|$: A small penalty for changing speed too often, keeping devices steady
   - Prioritisation ($\beta$): Humidity (`2000`) and Temperature (`1000`) have strong penalties alongside PM2.5 (`500`) and CO₂ (`10`), so health/comfort limits take priority over minor power savings when conditions are out of range.

2. **Stopping Devices From Fighting Each Other**:
   - All devices start at `0%` unless an issue is detected.
   - Heating vs. Cooling and Humidifying vs. Dehumidifying are strictly mutually exclusive (`if / elif`), so they never run against each other.
   - **Hysteresis bands** (for example, cooling turns ON above `24.6°C` and turns OFF once down to `23.6°C`) stop devices from rapidly flicking ON and OFF right at the threshold line.

3. **Accounting for Side Effects**:
   - The controller plans **Ventilation / Exhaust Fan**, **Air Purifier**, and **Dehumidifier / Humidifier** *first*, then passes their waste heat (`50 W` / `150 W` scaled by speed) and the outdoor heat brought in by ventilation directly into the **HVAC** calculation. That way, the HVAC immediately compensates instead of reacting late.

---

## 5. Key Improvements Made Over the Initial Prototype

While polishing and testing the project, we fixed several bugs and upgraded the simulation so it reflects real-world IoT behaviour:

- **Fixed code bugs & unit mismatches**: Removed dead/duplicate methods in `optimizer.py`, added the missing `find_best_humidifier_intensity()` method, fixed `AirPurifier.operate()` accidentally resetting `is_available`, fixed CO₂ dilution units in `simulation.py`, and fixed the time-axis label (`Hours`) in `evaluation.py`.
- **Added realistic device response times**: Previously, `response_time` was only stored as a number. Now `BaseDevice.step()` smoothly ramps each device toward its target speed (`3` to `10` minutes depending on the device).
- **Coupled outdoor weather & ventilation**: Ventilation now transfers real outdoor heat and moisture into the room instead of only changing CO₂.
- **Reduced rapid cycling (chattering)**: Added hysteresis bands in `controller.py` and switching penalties in `optimizer.py`, cutting abrupt device switches down dramatically while saving energy (`~19.8 kWh` → `13.46 kWh`).
- **Added dynamic 24-hour events & fault fallback**: Instead of keeping `8` people static all day, the simulation tests a crowd spike (`14` people), afternoon heat + PM2.5 spike, a 1-hour Ventilation breakdown (automatically handled by the **Exhaust Fan**), and a cool dry evening (`2` people) needing the **Humidifier**.
- **Expanded evaluation metrics**: Added Response Time, System Stability (intensity steps), Operational Efficiency (average active devices), and Fault Tolerance tracking on top of Compliance and Energy.

---

## 6. Results & What Each Output Means - ( The project has been further improved after the original submission deadline, with updates to the implementation, device coordination, optimisation logic, and simulation. )

Run the simulation anytime with:

```bash
python main.py
```

### Terminal Output 1: 24-Hour Simulation & Event Log

![24-Hour Simulation Log](plots/simulation_logs.png)

**What this output shows:**
- The room starts in an uncomfortable, stressed state (`28.0°C`, `68.0%` humidity, `1200 ppm` CO₂, `30.0 µg/m³` PM2.5, `8` people).
- Every 3 hours, the simulation prints a health check (`T`, `RH`, `CO2`, `PM2.5`, and live `Power` draw in Watts).
- You can clearly see the controller reacting to real-time changes throughout the day:
  - **06:00 (Minute 360)**: People jump from `8` to `14` — the system ramps up airflow and cooling to keep conditions steady.
  - **11:00 (Minute 660)**: Outdoor air heats to `27°C` and outdoor dust spikes (`+16 µg/m³/h` PM2.5) — power rises to `1100.0 W` at Hour 12 as the Air Purifier and HVAC fight the spike, holding PM2.5 at `12.60 µg/m³` (still safely under `15`).
  - **16:00 (Minute 960)**: Ventilation fails (`unavailable`) for 1 hour — the **Exhaust Fan** immediately steps in as backup until Ventilation recovers at **17:00**.
  - **19:00 (Minute 1140)**: Occupancy drops to `2` people and cool outdoor air (`18°C`) enters — total power drops down to `172.5 W` by Hour 21.

---

### Terminal Output 2: Final Evaluation Summary

![Simulation Evaluation Metrics](plots/simulation_evaluation.png)

**What each metric tells us:**
- **Compliance (`95.76% – 99.72%`)**: Even starting from a bad initial room and getting hit with a crowd spike, pollution wave, and hardware failure, all four indoor parameters stayed inside their healthy limits for **96% to 99.7%** of the entire 24-hour day.
- **Initial Response (`4` to `47 min`)**: Humidity entered target range in `4 min`, CO₂ in `16 min`, Temperature in `32 min`, and PM2.5 in `47 min`.
- **Total Energy Consumed (`13.46 kWh`)**: Total electricity used over 24 hours across all 6 devices (`13,462.13 Wh`), kept low by turning off idle devices and letting cool evening air help cool the room.
- **Stability (`212` steps `>5%`)**: Averaged across `1440` minutes and `6` devices, devices stayed smooth and steady without frantic rapid cycling.
- **Operational Efficiency (`1.97 / 6` active devices)**: On average, fewer than **2 out of 6** devices were running at any given minute — devices only ran when genuinely needed.
- **Fault Tolerance (`60/60` fault mins)**: During the entire 60-minute Ventilation outage, the **Exhaust Fan** automatically covered `100%` of the fault window so indoor air never went stale.

---

### Graph 1: Environmental Parameters Over Time

![Environmental Parameters Over Time](plots/environmental_parameters.png)

**What this graph signifies:**
- **Top-Left (Temperature)**: Drops quickly from `28°C` into the `22–25°C` safe zone (between the green and red dashed lines) and gently glides between `23.8°C` and `24.5°C` thanks to the hysteresis band—never crossing `25°C` again.
- **Top-Right (Humidity)**: Pulls down rapidly from `68%` to `~45%`. Around Hour 11–13, warm outdoor air pushes humidity up toward `58%`, **but** it stays below the `60%` red limit. Around Hour 20 (cool dry outdoor air + 2 people), it dips near `42%` where the Humidifier catches it before it drops below `40%`.
- **Bottom-Left (CO₂)**: Drops from `1200 ppm` to `~710 ppm` in minutes. The plateau around `780 ppm` between Hours `6–9` is the `14`-person crowd spike (held safely below `800 ppm`), and the bump at Hours `16–17` shows the Exhaust Fan seamlessly holding CO₂ under `800 ppm` while Ventilation was offline.
- **Bottom-Right (PM2.5)**: Drops linearly from `30 µg/m³` down to `10–11 µg/m³`. Between Hours `11–13`, the sudden outdoor dust spike pushes it briefly right to `15 µg/m³`, and the Air Purifier immediately knocks it back down into the safe zone.

---

### Graph 2: IoT Device Operating Levels

![IoT Device Operating Levels](plots/device_operating_levels.png)

**What this graph signifies:**
- Shows **which devices worked, when they worked, and at what intensity (`0–100%`)**—proving that all 6 devices coordinate rather than running blindly:
  - **Hour 0–1**: `HVAC` (blue), `Air Purifier` (green), `Ventilation` (orange), and `Dehumidifier` (red) ramp up together to fix the bad starting room, then power down once comfortable.
  - **Hours 6–9**: `Ventilation` hits `100%` and `Exhaust Fan` (brown) assists at `40%` for the `14`-person crowd; `HVAC` steps up to `50%` to handle the extra body heat.
  - **Hours 11–13**: `Air Purifier` (green) jumps to `100%` to clear the PM2.5 spike while `HVAC` runs at `50–90%` to offset the `27°C` outdoor air.
  - **Hours 16–17**: `Ventilation` (orange) drops straight to `0%` during its simulated failure, and `Exhaust Fan` (brown) immediately jumps to `80%` to take its place.
  - **Hours 19–21**: With only `2` people and cool `18°C` outdoor air, `HVAC` stays OFF (`0%`), `Ventilation` throttles down to `20%`, and `Humidifier` (purple) turns on (`30–40%`) to stop the air from getting too dry.

---

### Graph 3: Cumulative Energy Consumption

![Cumulative Energy Consumption](plots/energy_consumption.png)

**What this graph signifies:**
- Shows total energy climbing smoothly over the 24 hours to **`13.46 kWh`**.
- **Steeper slopes** appear only when heavy correction is truly needed: during the initial cooldown (**Hours 0–1**) and during the afternoon heat + pollution spike (**Hours 11–13**).
- **Flatter slopes** appear during calm periods (especially **Hours 19–21** when cool outdoor air helps keep HVAC off), visually confirming the energy savings of smart coordination.

---

## 7. Before vs. After: Initial Submission vs. Improved Results

To keep a clear record of how the system evolved, the original pre-deadline evaluation output and graphs (`plots/initial_*.png`) are preserved alongside the updated results above.

### Initial Baseline Output (Static `8` People, No Hysteresis, No Switching Penalty)

![Initial Simulation Evaluation](plots/initial_simulation_evaluation.png)

| Initial Environmental Parameters | Initial Device Operating Levels | Initial Energy Consumption |
| :---: | :---: | :---: |
| ![Initial Environmental Parameters](plots/initial_environmental_parameters.png) | ![Initial Device Operating Levels](plots/initial_device_operating_levels.png) | ![Initial Energy Consumption](plots/initial_energy_consumption.png) |

### Side-by-Side Comparison

| Metric | Initial Submission | Improved Version | Why It Changed |
| :--- | :---: | :---: | :--- |
| **Temperature Compliance** | `14.03%` | **`97.78%`** | Hysteresis band keeps room safely at `23.6–24.6°C` instead of hovering right on `25.0°C` |
| **Humidity Compliance** | `78.61%` | **`99.72%`** | Hysteresis + Humidifier fallback keeps humidity smoothly inside `40–60%` |
| **CO₂ Compliance** | `35.97%` | **`98.89%`** | Fixed CO₂ dilution units & eliminated sawtooth crossing over `800 ppm` |
| **PM2.5 Compliance** | `0.00%` | **`95.76%`** | Increased PM2.5 penalty (`beta = 500`) so purifier clears below `15 µg/m³` instead of stopping at `~15.2` |
| **Total 24h Energy** | `19,854.83 Wh` (`19.85 kWh`) | **`13,462.13 Wh` (`13.46 kWh`)** | **~32.2% energy saved** by stopping `0% ↔ 100%` chattering and leveraging cool outdoor air |
| **Dynamic Scenarios & Faults** | Static `8` people, no faults | **Crowd, Heat/Dust Spike & 60-min Fault** | Added `Exhaust Fan` fault fallback (`60/60` mins covered) and `response_time` ramping |

---

## 8. Current Limitations

- **Simulated hardware**: Sensors, noise, and device actuation run in Python memory rather than real physical hardware / MQTT brokers.
- **Single-step lookahead**: The optimiser predicts one minute ahead per step rather than planning over a multi-hour forecast window.
- **Single-zone room**: Assumes well-mixed indoor air in one room without wall thermal inertia or multi-room airflow sharing.
