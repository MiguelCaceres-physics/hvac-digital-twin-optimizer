import pandas as pd


def compute_total_energy(
    results_df: pd.DataFrame,
    dt_hours: float,
    power_column: str = "cooling_power",
) -> float:
    """
    Compute total HVAC energy consumption.

    Energy = sum(power * dt)
    """
    return float(results_df[power_column].sum() * dt_hours)


def compute_comfort_violations(
    results_df: pd.DataFrame,
    dt_hours: float,
    min_comfort_temperature: float = 22.0,
    max_comfort_temperature: float = 25.0,
    temperature_column: str = "indoor_temperature_c",
) -> float:
    """
    Compute total number of hours outside the comfort range.
    """
    outside_comfort = (
        (results_df[temperature_column] < min_comfort_temperature)
        | (results_df[temperature_column] > max_comfort_temperature)
    )

    return float(outside_comfort.sum() * dt_hours)


def compute_max_temperature(
    results_df: pd.DataFrame,
    temperature_column: str = "indoor_temperature_c",
) -> float:
    """
    Compute maximum indoor temperature.
    """
    return float(results_df[temperature_column].max())


def compute_min_temperature(
    results_df: pd.DataFrame,
    temperature_column: str = "indoor_temperature_c",
) -> float:
    """
    Compute minimum indoor temperature.
    """
    return float(results_df[temperature_column].min())


def compute_energy_cost(
    total_energy: float,
    price_per_energy_unit: float = 0.25,
) -> float:
    """
    Compute estimated energy cost using a constant electricity price.
    """
    return float(total_energy * price_per_energy_unit)


def compute_variable_energy_cost(
    results_df: pd.DataFrame,
    dt_hours: float,
    power_column: str = "cooling_power",
    price_column: str = "electricity_price",
) -> float:
    """
    Compute energy cost using a variable electricity price profile.
    """
    if price_column not in results_df.columns:
        raise ValueError(
            f"No se ha encontrado la columna '{price_column}' en results_df."
        )

    return float(
        (results_df[power_column] * results_df[price_column]).sum() * dt_hours
    )


def summarize_simulation(
    results_df: pd.DataFrame,
    dt_hours: float,
    min_comfort_temperature: float = 22.0,
    max_comfort_temperature: float = 25.0,
    price_per_energy_unit: float = 0.25,
) -> dict:
    """
    Compute a complete summary of the HVAC simulation.
    """
    total_energy = compute_total_energy(
        results_df=results_df,
        dt_hours=dt_hours,
    )

    comfort_violation_hours = compute_comfort_violations(
        results_df=results_df,
        dt_hours=dt_hours,
        min_comfort_temperature=min_comfort_temperature,
        max_comfort_temperature=max_comfort_temperature,
    )

    max_temperature = compute_max_temperature(results_df)
    min_temperature = compute_min_temperature(results_df)

    if "electricity_price" in results_df.columns:
        estimated_cost = compute_variable_energy_cost(
            results_df=results_df,
            dt_hours=dt_hours,
        )
    else:
        estimated_cost = compute_energy_cost(
            total_energy=total_energy,
            price_per_energy_unit=price_per_energy_unit,
        )

    return {
        "total_energy": total_energy,
        "estimated_cost": estimated_cost,
        "comfort_violation_hours": comfort_violation_hours,
        "max_indoor_temperature": max_temperature,
        "min_indoor_temperature": min_temperature,
    }
