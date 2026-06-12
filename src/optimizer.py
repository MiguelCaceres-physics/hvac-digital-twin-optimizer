from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from ortools.linear_solver import pywraplp

from metrics import summarize_simulation
from simulation import run_baseline_simulation
from tariff import generate_variable_tariff
from thermal_model import ThermalModelParams
from weather_generator import generate_summer_weather


FIGURES_DIR = Path("reports/figures")
REPORTS_DIR = Path("reports")
COMPARISON_PATH = REPORTS_DIR / "baseline_vs_optimized_summary.csv"


def run_optimized_simulation(
    initial_indoor_temperature: float = 26.0,
    dt_hours: float = 0.25,
    hours: int = 24,
    min_comfort_temperature: float = 22.0,
    max_comfort_temperature: float = 25.0,
    max_cooling_power: float = 6.0,
    comfort_penalty: float = 100.0,
) -> pd.DataFrame:
    """
    Optimize HVAC on/off schedule using a simplified linear thermal model.
    """

    params = ThermalModelParams()

    weather_df = generate_summer_weather(
        hours=hours,
        dt_hours=dt_hours,
    )

    tariff_df = generate_variable_tariff(
        hours=hours,
        dt_hours=dt_hours,
    )

    outdoor_temperatures = weather_df["outdoor_temperature_c"].to_numpy()
    electricity_prices = tariff_df["electricity_price"].to_numpy()
    time = weather_df["time_h"].to_numpy()

    n_steps = len(weather_df)

    solver = pywraplp.Solver.CreateSolver("CBC")

    if solver is None:
        raise RuntimeError(
            "No se ha podido crear el solver CBC de OR-Tools. "
            "Comprueba que ortools está instalado correctamente."
        )

    solver.SetTimeLimit(10000)

    print(f"Building optimization problem with {n_steps} time steps...")

    temperature_lower_bound = 10.0
    temperature_upper_bound = 45.0

    indoor_temperature = [
        solver.NumVar(
            temperature_lower_bound,
            temperature_upper_bound,
            f"indoor_temperature_{k}",
        )
        for k in range(n_steps)
    ]

    hvac_on = [
        solver.IntVar(0, 1, f"hvac_on_{k}")
        for k in range(n_steps - 1)
    ]

    slack_low = [
        solver.NumVar(0.0, solver.infinity(), f"slack_low_{k}")
        for k in range(n_steps)
    ]

    slack_high = [
        solver.NumVar(0.0, solver.infinity(), f"slack_high_{k}")
        for k in range(n_steps)
    ]

    solver.Add(indoor_temperature[0] == initial_indoor_temperature)

    for k in range(n_steps - 1):
        heat_exchange_coeff = dt_hours / (
            params.thermal_capacitance * params.thermal_resistance
        )

        cooling_coeff = (
            dt_hours
            * params.cooling_efficiency
            * max_cooling_power
            / params.thermal_capacitance
        )

        internal_gain_coeff = (
            dt_hours
            * params.internal_gains
            / params.thermal_capacitance
        )

        solver.Add(
            indoor_temperature[k + 1]
            == indoor_temperature[k]
            + heat_exchange_coeff * (
                outdoor_temperatures[k] - indoor_temperature[k]
            )
            - cooling_coeff * hvac_on[k]
            + internal_gain_coeff
        )

    for k in range(n_steps):
        solver.Add(
            indoor_temperature[k]
            >= min_comfort_temperature - slack_low[k]
        )

        solver.Add(
            indoor_temperature[k]
            <= max_comfort_temperature + slack_high[k]
        )

    energy_cost = solver.Sum(
        hvac_on[k] * max_cooling_power * dt_hours * electricity_prices[k]
        for k in range(n_steps - 1)
    )

    comfort_cost = solver.Sum(
        comfort_penalty * (slack_low[k] + slack_high[k])
        for k in range(n_steps)
    )

    solver.Minimize(energy_cost + comfort_cost)

    print("Solving optimization problem...")
    status = solver.Solve()
    print(f"Solver status: {status}")

    if status not in [pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE]:
        raise RuntimeError("No se ha encontrado una solución factible.")

    optimized_results = []

    for k in range(n_steps):
        if k < n_steps - 1:
            cooling_power = hvac_on[k].solution_value() * max_cooling_power
        else:
            cooling_power = 0.0

        optimized_results.append(
            {
                "time_h": time[k],
                "outdoor_temperature_c": outdoor_temperatures[k],
                "indoor_temperature_c": indoor_temperature[k].solution_value(),
                "cooling_power": cooling_power,
                "electricity_price": electricity_prices[k],
            }
        )

    return pd.DataFrame(optimized_results)


def plot_comparison(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
) -> None:
    """
    Plot baseline and optimized HVAC simulations.
    """

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax1 = plt.subplots(figsize=(10, 5))

    line_outdoor, = ax1.plot(
        baseline_df["time_h"],
        baseline_df["outdoor_temperature_c"],
        label="Outdoor temperature",
    )

    line_baseline, = ax1.plot(
        baseline_df["time_h"],
        baseline_df["indoor_temperature_c"],
        label="Indoor temperature - baseline",
    )

    line_optimized, = ax1.plot(
        optimized_df["time_h"],
        optimized_df["indoor_temperature_c"],
        label="Indoor temperature - optimized",
    )

    line_min = ax1.axhline(
        22.0,
        linestyle="--",
        label="Min comfort",
    )

    line_max = ax1.axhline(
        25.0,
        linestyle="--",
        label="Max comfort",
    )

    ax1.set_xlabel("Time [h]")
    ax1.set_ylabel("Temperature [°C]")
    ax1.set_title("Baseline vs Optimized HVAC Control")
    ax1.grid(alpha=0.3)

    ax2 = ax1.twinx()

    line_baseline_power = ax2.step(
        baseline_df["time_h"],
        baseline_df["cooling_power"],
        where="post",
        label="Cooling power - baseline",
    )[0]

    line_optimized_power = ax2.step(
        optimized_df["time_h"],
        optimized_df["cooling_power"],
        where="post",
        label="Cooling power - optimized",
    )[0]

    ax2.set_ylabel("Cooling power")

    lines = [
        line_outdoor,
        line_baseline,
        line_optimized,
        line_min,
        line_max,
        line_baseline_power,
        line_optimized_power,
    ]

    labels = [line.get_label() for line in lines]

    fig.legend(
        lines,
        labels,
        loc="lower center",
        ncol=3,
        frameon=True,
        bbox_to_anchor=(0.5, 0.01),
    )

    fig.subplots_adjust(bottom=0.28)

    output_path = FIGURES_DIR / "baseline_vs_optimized.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Figure saved to: {output_path}")


def plot_tariff_and_power(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
) -> None:
    """
    Plot electricity tariff and HVAC cooling power for both strategies.
    """

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax1 = plt.subplots(figsize=(10, 5))

    line_price, = ax1.plot(
        baseline_df["time_h"],
        baseline_df["electricity_price"],
        label="Electricity price",
    )

    ax1.set_xlabel("Time [h]")
    ax1.set_ylabel("Electricity price [€/energy unit]")
    ax1.set_title("Electricity Tariff and HVAC Power Schedule")
    ax1.grid(alpha=0.3)

    ax2 = ax1.twinx()

    line_baseline_power = ax2.step(
        baseline_df["time_h"],
        baseline_df["cooling_power"],
        where="post",
        label="Cooling power - baseline",
    )[0]

    line_optimized_power = ax2.step(
        optimized_df["time_h"],
        optimized_df["cooling_power"],
        where="post",
        label="Cooling power - optimized",
    )[0]

    ax2.set_ylabel("Cooling power")

    lines = [
        line_price,
        line_baseline_power,
        line_optimized_power,
    ]

    labels = [line.get_label() for line in lines]

    fig.legend(
        lines,
        labels,
        loc="lower center",
        ncol=3,
        frameon=True,
        bbox_to_anchor=(0.5, 0.02),
    )

    fig.subplots_adjust(bottom=0.22)

    output_path = FIGURES_DIR / "tariff_and_power_schedule.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Figure saved to: {output_path}")


def print_comparison_summary(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
    dt_hours: float,
) -> None:
    """
    Print and save a comparison between baseline and optimized strategies.
    """

    baseline_summary = summarize_simulation(
        results_df=baseline_df,
        dt_hours=dt_hours,
        min_comfort_temperature=22.0,
        max_comfort_temperature=25.0,
        price_per_energy_unit=0.25,
    )

    optimized_summary = summarize_simulation(
        results_df=optimized_df,
        dt_hours=dt_hours,
        min_comfort_temperature=22.0,
        max_comfort_temperature=25.0,
        price_per_energy_unit=0.25,
    )

    comparison_df = pd.DataFrame(
        {
            "metric": [
                "total_energy",
                "estimated_cost",
                "comfort_violation_hours",
                "max_indoor_temperature",
                "min_indoor_temperature",
            ],
            "baseline": [
                baseline_summary["total_energy"],
                baseline_summary["estimated_cost"],
                baseline_summary["comfort_violation_hours"],
                baseline_summary["max_indoor_temperature"],
                baseline_summary["min_indoor_temperature"],
            ],
            "optimized": [
                optimized_summary["total_energy"],
                optimized_summary["estimated_cost"],
                optimized_summary["comfort_violation_hours"],
                optimized_summary["max_indoor_temperature"],
                optimized_summary["min_indoor_temperature"],
            ],
        }
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    comparison_df.to_csv(COMPARISON_PATH, index=False)

    print()
    print("Baseline vs optimized summary")
    print("-----------------------------")
    print(comparison_df.to_string(index=False))
    print()
    print(f"Summary saved to: {COMPARISON_PATH}")

    energy_change = (
        1.0
        - optimized_summary["total_energy"] / baseline_summary["total_energy"]
    ) * 100.0

    cost_saving = (
        1.0
        - optimized_summary["estimated_cost"]
        / baseline_summary["estimated_cost"]
    ) * 100.0

    print()
    print(f"Energy change: {energy_change:.2f} %")
    print(f"Cost saving: {cost_saving:.2f} %")


def main() -> None:
    dt_hours = 0.25
    hours = 24

    baseline_df = run_baseline_simulation(
        initial_indoor_temperature=26.0,
        dt_hours=dt_hours,
        hours=hours,
    )

    tariff_df = generate_variable_tariff(
        hours=hours,
        dt_hours=dt_hours,
    )

    baseline_df["electricity_price"] = tariff_df["electricity_price"].values

    optimized_df = run_optimized_simulation(
        initial_indoor_temperature=26.0,
        dt_hours=dt_hours,
        hours=hours,
        min_comfort_temperature=22.0,
        max_comfort_temperature=25.0,
        max_cooling_power=6.0,
        comfort_penalty=100.0,
    )

    plot_comparison(
        baseline_df=baseline_df,
        optimized_df=optimized_df,
    )

    plot_tariff_and_power(
        baseline_df=baseline_df,
        optimized_df=optimized_df,
    )

    print_comparison_summary(
        baseline_df=baseline_df,
        optimized_df=optimized_df,
        dt_hours=dt_hours,
    )


if __name__ == "__main__":
    main()
