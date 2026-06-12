from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from thermal_model import ThermalModelParams, indoor_temperature_step
from weather_generator import generate_summer_weather
from metrics import summarize_simulation

FIGURES_DIR = Path("/home/marijuani/hvac-digital-twin-optimizer/reports/figures")


def thermostat_controller(
    indoor_temperature: float,
    setpoint: float = 24.0,
    deadband: float = 0.5,
    max_cooling_power: float = 6.0,
) -> float:
    """
    Simple thermostat controller.

    Cooling is activated when indoor temperature is above setpoint + deadband.
    Cooling is disabled when indoor temperature is below setpoint - deadband.
    """

    if indoor_temperature > setpoint + deadband:
        return max_cooling_power

    if indoor_temperature < setpoint - deadband:
        return 0.0

    return 0.0


def run_baseline_simulation(
    initial_indoor_temperature: float = 26.0,
    dt_hours: float = 0.25,
    hours: int = 24,
) -> pd.DataFrame:
    """
    Run a baseline HVAC simulation using a simple thermostat controller.
    """

    params = ThermalModelParams()

    weather_df = generate_summer_weather(
        hours=hours,
        dt_hours=dt_hours,
    )

    indoor_temperature = initial_indoor_temperature

    results = []

    for _, row in weather_df.iterrows():
        time_h = row["time_h"]
        outdoor_temperature = row["outdoor_temperature_c"]

        cooling_power = thermostat_controller(
            indoor_temperature=indoor_temperature,
        )

        results.append(
            {
                "time_h": time_h,
                "outdoor_temperature_c": outdoor_temperature,
                "indoor_temperature_c": indoor_temperature,
                "cooling_power": cooling_power,
            }
        )

        indoor_temperature = indoor_temperature_step(
            indoor_temperature=indoor_temperature,
            outdoor_temperature=outdoor_temperature,
            cooling_power=cooling_power,
            dt_hours=dt_hours,
            params=params,
        )

    return pd.DataFrame(results)


def plot_baseline_results(results_df: pd.DataFrame) -> None:
    """
    Plot indoor/outdoor temperature and HVAC cooling power.
    """

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax1 = plt.subplots(figsize=(9, 5))

    line_outdoor, = ax1.plot(
        results_df["time_h"],
        results_df["outdoor_temperature_c"],
        label="Outdoor temperature",
    )

    line_indoor, = ax1.plot(
        results_df["time_h"],
        results_df["indoor_temperature_c"],
        label="Indoor temperature",
    )

    line_setpoint = ax1.axhline(
        24.0,
        linestyle="--",
        label="Setpoint",
    )

    ax1.set_xlabel("Time [h]")
    ax1.set_ylabel("Temperature [°C]")
    ax1.set_title("Baseline HVAC Simulation")
    ax1.grid(alpha=0.3)

    ax2 = ax1.twinx()

    line_cooling = ax2.step(
        results_df["time_h"],
        results_df["cooling_power"],
        where="post",
        label="Cooling power",
    )[0]

    ax2.set_ylabel("Cooling power")

    lines = [
        line_outdoor,
        line_indoor,
        line_setpoint,
        line_cooling,
    ]

    labels = [line.get_label() for line in lines]

    fig.legend(
        lines,
        labels,
        loc="lower center",
        ncol=4,
        frameon=True,
        bbox_to_anchor=(0.5, 0.02),
    )

    fig.subplots_adjust(bottom=0.22)

    output_path = FIGURES_DIR / "baseline_simulation.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Figure saved to: {output_path}")


def main() -> None:
    results_df = run_baseline_simulation()

    print(results_df.head())
    print()
    print(results_df.tail())

    plot_baseline_results(results_df)

    dt_hours = results_df["time_h"].iloc[1] - results_df["time_h"].iloc[0]

    summary = summarize_simulation(
    results_df=results_df,
    dt_hours=dt_hours,
    min_comfort_temperature=22.0,
    max_comfort_temperature=25.0,
    price_per_energy_unit=0.25,
    )

    print()
    print("Baseline simulation summary")
    print("---------------------------")
    print(f"Total cooling energy: {summary['total_energy']:.2f} energy units")
    print(f"Estimated cost: {summary['estimated_cost']:.2f} €")
    print(f"Comfort violation hours: {summary['comfort_violation_hours']:.2f} h")
    print(f"Max indoor temperature: {summary['max_indoor_temperature']:.2f} °C")
    print(f"Min indoor temperature: {summary['min_indoor_temperature']:.2f} °C")
if __name__ == "__main__":
    main()
