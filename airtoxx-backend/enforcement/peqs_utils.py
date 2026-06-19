"""
Shared PEQS compliance threshold utilities.

Reads PEQS thresholds from the database (PEQSThresholdConfig)
and falls back to Pakistan PEQS 2024 defaults when no config exists.

Used by:
- telemetry/models.py  (check_peqs_compliance)
- enforcement/violation_detector.py  (threshold values for tickets)
- seed scripts          (PEQS determination on generated data)
"""

from .models import PEQSThresholdConfig

# Pakistan PEQS 2024 Industrial Emission Standards (default fallback)
DEFAULT_THRESHOLDS = [
    {"key": "pm25",   "name": "PM2.5",           "unit": "µg/m³", "limit": 75.0,  "averaging": "24-hour", "field": "pm25"},
    {"key": "pm10",   "name": "PM10",            "unit": "µg/m³", "limit": 150.0, "averaging": "24-hour", "field": "pm10"},
    {"key": "co",     "name": "Carbon Monoxide",  "unit": "ppm",   "limit": 10.0,  "averaging": "8-hour",  "field": "mq7_co"},
    {"key": "no2",    "name": "Nitrogen Dioxide", "unit": "ppb",   "limit": 80.0,  "averaging": "1-hour",  "field": "mq135_no2"},
    {"key": "so2",    "name": "Sulfur Dioxide",   "unit": "ppm",   "limit": 2.5,   "averaging": "1-hour",  "field": None},
    {"key": "o3",     "name": "Ozone",            "unit": "ppm",   "limit": 0.2,   "averaging": "1-hour",  "field": None},
    {"key": "voc",    "name": "VOC",              "unit": "ppb",   "limit": 500.0, "averaging": "1-hour",  "field": "voc"},
]


def get_thresholds():
    """
    Load PEQS thresholds from database, fall back to PEQS 2024 defaults.

    Returns:
        list[dict]: Ordered list of threshold entries with keys:
            key, name, unit, limit, averaging, field
    """
    try:
        config = PEQSThresholdConfig.objects(is_active=True).first()
        if config and config.thresholds and len(config.thresholds) > 0:
            return config.thresholds
    except Exception:
        pass
    return DEFAULT_THRESHOLDS


def get_threshold_by_pollutant(pollutant_key):
    """
    Get the threshold limit for a specific pollutant.

    Args:
        pollutant_key (str): e.g. 'pm25', 'co', 'no2'

    Returns:
        float|None: The limit value, or None if pollutant not configured
    """
    thresholds = get_thresholds()
    for t in thresholds:
        if t.get('key') == pollutant_key:
            return t.get('limit')
    return None


def get_threshold_map():
    """
    Get all thresholds as a dict keyed by pollutant_key for fast lookup.

    Returns:
        dict: { 'pm25': 75.0, 'pm10': 150.0, ... }
    """
    thresholds = get_thresholds()
    return {t['key']: t['limit'] for t in thresholds if t.get('limit') is not None}


def check_peqs_compliance(reading):
    """
    Check a GasReading against PEQS thresholds and return compliance status.
    This is the shared function that replaces the inline logic in models.py.

    Args:
        reading: GasReading instance with pm25, pm10, mq7_co, mq135_no2, voc fields

    Returns:
        tuple: (peqs_compliance dict, violations list, violation_severity str)
    """
    thresholds = get_threshold_map()
    peqs_compliance = {}
    violations = []

    # Map pollutant keys to reading attributes
    field_map = {
        'pm25': 'pm25',
        'pm10': 'pm10',
        'co': 'mq7_co',
        'no2': 'mq135_no2',
        'voc': 'voc',
    }

    for key, limit in thresholds.items():
        field = field_map.get(key)
        if field is None:
            continue  # Pollutant not tracked in GasReading (e.g. SO2, O3)
        value = getattr(reading, field, None)
        if value is not None:
            if value <= limit:
                peqs_compliance[key] = 'compliant'
            else:
                peqs_compliance[key] = 'non_compliant'
                violations.append(key)

    # Derive severity from count of violations
    if len(violations) == 0:
        severity = 'none'
    elif len(violations) <= 2:
        severity = 'minor'
    elif len(violations) <= 4:
        severity = 'major'
    else:
        severity = 'critical'

    return peqs_compliance, violations, severity


def seed_default_peqs_thresholds():
    """
    Seed the default PEQS 2024 thresholds into the database if none exist.
    Safe to call on every startup — only creates if document is missing.
    """
    try:
        existing = PEQSThresholdConfig.objects(is_active=True).first()
        if existing:
            return existing

        config = PEQSThresholdConfig(
            id='default',
            thresholds=DEFAULT_THRESHOLDS,
            is_active=True,
        )
        config.save()
        return config
    except Exception:
        return None
