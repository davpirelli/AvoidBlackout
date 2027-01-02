"""Consumo totale delle ultime ore, ricostruito dallo storico di Home Assistant."""
from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import HISTORY_BUCKET, HISTORY_HOURS

Reading = tuple[float, float]  # (timestamp, Watt)


def merge_readings(
    sensors: list[list[Reading]], start: float, end: float, bucket: int
) -> list[list[float]]:
    """Somma i sensori e riduce la serie a [secondi da start, minimo, massimo].

    Come nel coordinator, un sensore senza nuovi valori mantiene l'ultimo noto.
    Minimo e massimo per intervallo conservano sia i picchi sia i rientri, che
    servono per capire se un superamento è durato più del debounce. Un intervallo
    uguale al precedente viene omesso.
    """
    readings = sorted(
        (ts, index, watts) for index, sensor in enumerate(sensors) for ts, watts in sensor
    )
    points: list[list[float]] = []
    latest: dict[int, float] = {}
    position = 0

    # Valori già in vigore all'inizio del periodo
    while position < len(readings) and readings[position][0] <= start:
        latest[readings[position][1]] = readings[position][2]
        position += 1

    offset = 0
    while start + offset < end:
        limit = min(start + offset + bucket, end)
        totals = [sum(latest.values())] if latest else []
        while position < len(readings) and readings[position][0] < limit:
            latest[readings[position][1]] = readings[position][2]
            totals.append(sum(latest.values()))
            position += 1
        if totals:
            low, high = round(min(totals)), round(max(totals))
            if not points or points[-1][1:] != [low, high]:
                points.append([offset, low, high])
        offset += bucket
    return points


def _parse(states: list[dict[str, Any]]) -> list[Reading]:
    """Letture valide da stati in formato compresso (s = stato, lu = istante)."""
    readings = []
    for state in states:
        try:
            readings.append((float(state["lu"]), float(state["s"])))
        except (KeyError, TypeError, ValueError):
            continue  # unknown / unavailable: resta valido l'ultimo valore
    return readings


async def async_get_power_history(hass: HomeAssistant, sensors: list[str]) -> dict[str, Any]:
    """Storico del consumo totale; senza punti se il recorder non ha dati."""
    end = dt_util.utcnow()
    start = end - timedelta(hours=HISTORY_HOURS)
    points: list[list[float]] = []

    if "recorder" in hass.config.components:
        from homeassistant.components.recorder import get_instance, history

        def _load() -> list[list[float]]:
            states = history.get_significant_states(
                hass,
                start,
                end,
                sensors,
                significant_changes_only=False,
                minimal_response=True,
                no_attributes=True,
                compressed_state_format=True,
            )
            return merge_readings(
                [_parse(states.get(sensor, [])) for sensor in sensors],
                start.timestamp(),
                end.timestamp(),
                HISTORY_BUCKET,
            )

        points = await get_instance(hass).async_add_executor_job(_load)

    return {
        "start": start.isoformat(),
        "duration": HISTORY_HOURS * 3600,
        "bucket": HISTORY_BUCKET,
        "points": points,
    }
