from dataclasses import dataclass


@dataclass
class ThermalModelParams:
    """
    Parameters of a simplified first-order RC thermal model.

    The model is intended for a cooling scenario.

    Equation:
        C dT_in/dt = (T_out - T_in) / R - eta * P_cooling + Q_internal
    """

    thermal_resistance: float = 2.0
    thermal_capacitance: float = 8.0
    cooling_efficiency: float = 1.0
    internal_gains: float = 0.3


def indoor_temperature_step(
    indoor_temperature: float,
    outdoor_temperature: float,
    cooling_power: float,
    dt_hours: float,
    params: ThermalModelParams,
) -> float:
    """
    Compute one time step of the indoor temperature.
    """

    heat_exchange = (
        outdoor_temperature - indoor_temperature
    ) / params.thermal_resistance

    cooling_effect = params.cooling_efficiency * cooling_power

    dT_dt = (
        heat_exchange
        - cooling_effect
        + params.internal_gains
    ) / params.thermal_capacitance

    next_temperature = indoor_temperature + dt_hours * dT_dt

    return next_temperature
