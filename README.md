# HVAC Digital Twin Optimizer

Simplified digital twin for HVAC energy optimization.

This project simulates the indoor temperature of a room using a first-order thermal RC model. The objective is to compare a basic thermostat control strategy with an optimization-based HVAC schedule that reduces operating cost while maintaining thermal comfort.

## Objectives

* Build a simplified thermal model of a room.
* Simulate indoor temperature evolution under synthetic outdoor weather conditions.
* Estimate HVAC energy consumption and operating cost.
* Implement a baseline thermostat controller.
* Implement an optimization-based controller using mixed-integer linear programming.
* Compare comfort violations, energy consumption and cost.
* Provide an interactive Streamlit dashboard.

## Physical model

The room is represented using a first-order RC thermal model:

```text
C dT_in/dt = (T_out - T_in) / R - eta P_cooling + Q_internal
```

where:

* `T_in`: indoor temperature.
* `T_out`: outdoor temperature.
* `R`: thermal resistance.
* `C`: thermal capacitance.
* `P_cooling`: HVAC cooling power.
* `eta`: cooling efficiency factor.
* `Q_internal`: internal heat gains.

## Project structure

```text
hvac-digital-twin-optimizer/
├── app/
│   └── streamlit_app.py
├── data/
├── notebooks/
├── reports/
│   ├── baseline_vs_optimized_summary.csv
│   ├── figures/
│   │   ├── baseline_simulation.png
│   │   ├── baseline_vs_optimized.png
│   │   └── tariff_and_power_schedule.png
│   └── screenshots/
├── src/
│   ├── thermal_model.py
│   ├── weather_generator.py
│   ├── simulation.py
│   ├── metrics.py
│   ├── tariff.py
│   └── optimizer.py
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the baseline thermal simulation:

```bash
python src/simulation.py
```

Run the optimization study:

```bash
python src/optimizer.py
```

This generates:

```text
reports/figures/baseline_simulation.png
reports/figures/baseline_vs_optimized.png
reports/figures/tariff_and_power_schedule.png
reports/baseline_vs_optimized_summary.csv
```

## Streamlit dashboard

The project includes an interactive Streamlit dashboard:

```bash
streamlit run app/streamlit_app.py
```

The dashboard allows the user to modify:

* Initial indoor temperature.
* Comfort temperature range.
* Maximum cooling power.
* Comfort penalty.

It displays:

* Summary metrics.
* Energy change.
* Cost saving.
* Indoor temperature evolution.
* Electricity tariff and HVAC power schedule.
* Raw simulation data.

## Optimization approach

The optimized controller uses a simplified linear thermal model and a mixed-integer optimization formulation.

The main decision variable represents whether the HVAC system is on or off at each time step. The objective function minimizes electricity cost under a variable tariff while penalizing violations of the thermal comfort range.

## Results

The project compares a baseline thermostat controller against an optimization-based control strategy.

The comparison includes:

* Total HVAC energy consumption.
* Estimated operating cost.
* Comfort violation hours.
* Maximum indoor temperature.
* Minimum indoor temperature.

The generated figures show the indoor temperature evolution, the optimized HVAC schedule and the influence of the electricity tariff on the control strategy.

## Demo

![Streamlit dashboard](reports/screenshots/streamlit_dashboard.png)

