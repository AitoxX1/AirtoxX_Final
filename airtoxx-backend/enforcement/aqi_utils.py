"""
Shared AQI calculation utilities.

Reads AQI breakpoints from the database (AQIBreakpointConfig)
and falls back to US EPA defaults when no config exists.

Used by:
- telemetry/models.py  (calculate_aqi)
- telemetry/views.py   (dashboard get_aqi_from_pm25)
- seed scripts          (AQI computation on generated data)
"""

from .models import AQIBreakpointConfig

# US EPA PM2.5 → AQI breakpoints (default fallback)
DEFAULT_BREAKPOINTS = [
    {"pm_low": 0.0,   "pm_high": 12.0,  "aqi_low": 0,   "aqi_high": 50,  "category": "Good",                   "category_key": "good"},
    {"pm_low": 12.1,  "pm_high": 35.4,  "aqi_low": 51,  "aqi_high": 100, "category": "Moderate",               "category_key": "moderate"},
    {"pm_low": 35.5,  "pm_high": 55.4,  "aqi_low": 101, "aqi_high": 150, "category": "Unhealthy for Sensitive", "category_key": "unhealthy_sensitive"},
    {"pm_low": 55.5,  "pm_high": 150.4, "aqi_low": 151, "aqi_high": 200, "category": "Unhealthy",              "category_key": "unhealthy"},
    {"pm_low": 150.5, "pm_high": 250.4, "aqi_low": 201, "aqi_high": 300, "category": "Very Unhealthy",         "category_key": "very_unhealthy"},
    {"pm_low": 250.5, "pm_high": 500.0, "aqi_low": 301, "aqi_high": 500, "category": "Hazardous",              "category_key": "hazardous"},
]


def get_breakpoints():
    """
    Load AQI breakpoints from database, fall back to EPA defaults.

    Returns:
        list[dict]: Ordered list of breakpoint entries with keys:
            pm_low, pm_high, aqi_low, aqi_high, category, category_key
    """
    try:
        config = AQIBreakpointConfig.objects(is_active=True).first()
        if config and config.breakpoints and len(config.breakpoints) > 0:
            # Sort by pm_low to ensure correct order
            return sorted(config.breakpoints, key=lambda b: b.get('pm_low', 0))
    except Exception:
        pass
    return DEFAULT_BREAKPOINTS


def get_aqi_from_pm25(pm25):
    """
    Convert a PM2.5 value (µg/m³) to AQI and category using configured breakpoints.

    Args:
        pm25 (float|None): PM2.5 concentration in µg/m³

    Returns:
        tuple: (aqi: int|None, category_key: str)
            - If pm25 is None or <= 0: (None, 'unknown')
    """
    if not pm25 or pm25 <= 0:
        return None, 'unknown'

    breakpoints = get_breakpoints()

    for bp in breakpoints:
        pm_low = bp.get('pm_low', 0)
        pm_high = bp.get('pm_high', 500)
        aqi_low = bp.get('aqi_low', 0)
        aqi_high = bp.get('aqi_high', 500)
        category_key = bp.get('category_key', 'unknown')

        if pm_low <= pm25 <= pm_high:
            # Linear interpolation
            aqi = round(
                ((aqi_high - aqi_low) / (pm_high - pm_low)) * (pm25 - pm_low) + aqi_low
            )
            return aqi, category_key

    # Fallback: above highest breakpoint
    return 500, 'hazardous'


def seed_default_breakpoints():
    """
    Seed the default EPA breakpoints into the database if none exist.
    Safe to call on every startup — only creates if document is missing.
    """
    try:
        existing = AQIBreakpointConfig.objects(is_active=True).first()
        if existing:
            return existing

        config = AQIBreakpointConfig(
            id='default',
            breakpoints=DEFAULT_BREAKPOINTS,
            is_active=True,
        )
        config.save()
        return config
    except Exception:
        return None
