import numpy as np
import pandas as pd


def generate_summer_weather(
    hours: int = 24,
    dt_hours: float = 0.25,
    mean_temperature: float = 30.0,
    amplitude: float = 6.0,
    minimum_hour: float = 6.0,
) -> pd.DataFrame:
    """
    Generate a synthetic summer outdoor temperature profile.

    The profile follows a sinusoidal daily cycle, with the minimum
    temperature around `minimum_hour`.

    Parameters
    ----------
    hours:
        Total simulation time in hours.

    dt_hours:
        Time step in hours.

    mean_temperature:
        Daily mean outdoor temperature in Celsius.

    amplitude:
        Daily temperature amplitude in Celsius.

    minimum_hour:
        Hour at which the minimum temperature occurs.

    Returns
    -------
    pd.DataFrame
        DataFrame with time and outdoor temperature.
    """

    time = np.arange(0, hours + dt_hours, dt_hours)

    angular_frequency = 2.0 * np.pi / 24.0

    outdoor_temperature = mean_temperature - amplitude * np.cos(
        angular_frequency * (time - minimum_hour)
    )

    return pd.DataFrame(
        {
            "time_h": time,
            "outdoor_temperature_c": outdoor_temperature,
        }
    )
