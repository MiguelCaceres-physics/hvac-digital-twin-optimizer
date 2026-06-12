import numpy as np
import pandas as pd


def generate_variable_tariff(
    hours: int = 24,
    dt_hours: float = 0.25,
    off_peak_price: float = 0.15,
    mid_price: float = 0.25,
    peak_price: float = 0.40,
) -> pd.DataFrame:
    """
    Generate a simple time-of-use electricity tariff.

    Off-peak:
        00:00 - 08:00
    Mid-price:
        08:00 - 18:00 and 22:00 - 24:00
    Peak:
        18:00 - 22:00
    """

    time = np.arange(0, hours + dt_hours, dt_hours)

    prices = []

    for t in time:
        hour = t % 24

        if 0 <= hour < 8:
            price = off_peak_price
        elif 18 <= hour < 22:
            price = peak_price
        else:
            price = mid_price

        prices.append(price)

    return pd.DataFrame(
        {
            "time_h": time,
            "electricity_price": prices,
        }
    )
