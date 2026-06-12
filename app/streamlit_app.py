from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from metrics import summarize_simulation
from optimizer import run_optimized_simulation
from simulation import run_baseline_simulation
from tariff import generate_variable_tariff


def build_summary_table(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
    dt_hours: float,
    min_comfort_temperature: float,
    max_comfort_temperature: float,
) -> pd.DataFrame:
    baseline_summary = summarize_simulation(
        results_df=baseline_df,
        dt_hours=dt_hours,
        min_comfort_temperature=min_comfort_temperature,
        max_comfort_temperature=max_comfort_temperature,
    )

    optimized_summary = summarize_simulation(
        results_df=optimized_df,
        dt_hours=dt_hours,
        min_comfort_temperature=min_comfort_temperature,
        max_comfort_temperature=max_comfort_temperature,
    )

    return pd.DataFrame(
        {
            "Metric": [
                "Total energy",
                "Estimated cost",
                "Comfort violation hours",
                "Max indoor temperature",
                "Min indoor temperature",
            ],
            "Baseline": [
                baseline_summary["total_energy"],
                baseline_summary["estimated_cost"],
                baseline_summary["comfort_violation_hours"],
                baseline_summary["max_indoor_temperature"],
                baseline_summary["min_indoor_temperature"],
            ],
            "Optimized": [
                optimized_summary["total_energy"],
                optimized_summary["estimated_cost"],
                optimized_summary["comfort_violation_hours"],
                optimized_summary["max_indoor_temperature"],
                optimized_summary["min_indoor_temperature"],
            ],
        }
    )


def plot_temperature_comparison(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
    min_comfort_temperature: float,
    max_comfort_temperature: float,
):
    fig, ax = plt.subplots(figsize=(10, 5))

    ax.plot(
        baseline_df["time_h"],
        baseline_df["outdoor_temperature_c"],
        label="Outdoor temperature",
    )

    ax.plot(
        baseline_df["time_h"],
        baseline_df["indoor_temperature_c"],
        label="Indoor temperature - baseline",
    )

    ax.plot(
        optimized_df["time_h"],
        optimized_df["indoor_temperature_c"],
        label="Indoor temperature - optimized",
    )

    ax.axhline(
        min_comfort_temperature,
        linestyle="--",
        label="Min comfort",
    )

    ax.axhline(
        max_comfort_temperature,
        linestyle="--",
        label="Max comfort",
    )

    ax.set_xlabel("Time [h]")
    ax.set_ylabel("Temperature [°C]")
    ax.set_title("Indoor Temperature Evolution")
    ax.grid(alpha=0.3)
    ax.legend(loc="best")

    fig.tight_layout()

    return fig


def plot_tariff_power_comparison(
    baseline_df: pd.DataFrame,
    optimized_df: pd.DataFrame,
):
    fig, ax1 = plt.subplots(figsize=(10, 5))

    ax1.plot(
        baseline_df["time_h"],
        baseline_df["electricity_price"],
        label="Electricity price",
    )

    ax1.set_xlabel("Time [h]")
    ax1.set_ylabel("Electricity price [€/energy unit]")
    ax1.grid(alpha=0.3)

    ax2 = ax1.twinx()

    ax2.step(
        baseline_df["time_h"],
        baseline_df["cooling_power"],
        where="post",
        label="Cooling power - baseline",
    )

    ax2.step(
        optimized_df["time_h"],
        optimized_df["cooling_power"],
        where="post",
        label="Cooling power - optimized",
    )

    ax2.set_ylabel("Cooling power")

    lines_1, labels_1 = ax1.get_legend_handles_labels()
    lines_2, labels_2 = ax2.get_legend_handles_labels()

    ax1.legend(
        lines_1 + lines_2,
        labels_1 + labels_2,
        loc="best",
    )

    ax1.set_title("Electricity Tariff and HVAC Power Schedule")

    fig.tight_layout()

    return fig


def main() -> None:
    st.set_page_config(
        page_title="HVAC Digital Twin Optimizer",
        page_icon="🏠",
        layout="wide",
    )

    st.title("HVAC Digital Twin Optimizer 🏠⚙️")

    st.markdown(
        """
        This dashboard simulates a simplified HVAC digital twin and compares a
        baseline thermostat strategy against an optimization-based control strategy.
        """
    )

    st.sidebar.header("Simulation parameters")

    initial_temperature = st.sidebar.slider(
        "Initial indoor temperature [°C]",
        min_value=20.0,
        max_value=32.0,
        value=26.0,
        step=0.5,
    )

    min_comfort_temperature = st.sidebar.slider(
        "Minimum comfort temperature [°C]",
        min_value=18.0,
        max_value=24.0,
        value=22.0,
        step=0.5,
    )

    max_comfort_temperature = st.sidebar.slider(
        "Maximum comfort temperature [°C]",
        min_value=23.0,
        max_value=30.0,
        value=25.0,
        step=0.5,
    )

    max_cooling_power = st.sidebar.slider(
        "Maximum cooling power",
        min_value=2.0,
        max_value=10.0,
        value=6.0,
        step=0.5,
    )

    comfort_penalty = st.sidebar.slider(
        "Comfort penalty",
        min_value=10.0,
        max_value=300.0,
        value=100.0,
        step=10.0,
    )

    dt_hours = 0.25
    hours = 24

    if st.button("Run simulation"):
        baseline_df = run_baseline_simulation(
            initial_indoor_temperature=initial_temperature,
            dt_hours=dt_hours,
            hours=hours,
        )

        tariff_df = generate_variable_tariff(
            hours=hours,
            dt_hours=dt_hours,
        )

        baseline_df["electricity_price"] = tariff_df["electricity_price"].values

        optimized_df = run_optimized_simulation(
            initial_indoor_temperature=initial_temperature,
            dt_hours=dt_hours,
            hours=hours,
            min_comfort_temperature=min_comfort_temperature,
            max_comfort_temperature=max_comfort_temperature,
            max_cooling_power=max_cooling_power,
            comfort_penalty=comfort_penalty,
        )

        summary_df = build_summary_table(
            baseline_df=baseline_df,
            optimized_df=optimized_df,
            dt_hours=dt_hours,
            min_comfort_temperature=min_comfort_temperature,
            max_comfort_temperature=max_comfort_temperature,
        )

        st.subheader("Summary metrics")
        st.dataframe(summary_df, use_container_width=True)

        baseline_energy = summary_df.loc[
            summary_df["Metric"] == "Total energy", "Baseline"
        ].iloc[0]

        optimized_energy = summary_df.loc[
            summary_df["Metric"] == "Total energy", "Optimized"
        ].iloc[0]

        baseline_cost = summary_df.loc[
            summary_df["Metric"] == "Estimated cost", "Baseline"
        ].iloc[0]

        optimized_cost = summary_df.loc[
            summary_df["Metric"] == "Estimated cost", "Optimized"
        ].iloc[0]

        energy_change = (1.0 - optimized_energy / baseline_energy) * 100.0
        cost_saving = (1.0 - optimized_cost / baseline_cost) * 100.0

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Energy change", f"{energy_change:.2f} %")

        with col2:
            st.metric("Cost saving", f"{cost_saving:.2f} %")

        st.subheader("Temperature comparison")
        fig_temp = plot_temperature_comparison(
            baseline_df=baseline_df,
            optimized_df=optimized_df,
            min_comfort_temperature=min_comfort_temperature,
            max_comfort_temperature=max_comfort_temperature,
        )
        st.pyplot(fig_temp)

        st.subheader("Tariff and HVAC power schedule")
        fig_power = plot_tariff_power_comparison(
            baseline_df=baseline_df,
            optimized_df=optimized_df,
        )
        st.pyplot(fig_power)

        st.subheader("Raw simulation data")
        st.write("Baseline")
        st.dataframe(baseline_df, use_container_width=True)

        st.write("Optimized")
        st.dataframe(optimized_df, use_container_width=True)

    else:
        st.info("Configure the parameters in the sidebar and press Run simulation.")


if __name__ == "__main__":
    main()
