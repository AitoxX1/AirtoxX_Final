"""
Fuzzy Logic AQI Predictor.

Uses skfuzzy library to implement a Mamdani fuzzy inference system
for AQI prediction. Works immediately without any training data.

All variable ranges, membership functions, and rules can be configured
from the database via the FuzzyConfig frontend page (EPA/Super Admin only).

On first startup, automatically seeds default values to the database.
"""

import logging
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

# Try to import skfuzzy - gracefully degrade if not available
# try:
#     import skfuzzy as fuzz
#     from skfuzzy import control as ctrl
#     FUZZY_AVAILABLE = True
# except ImportError:
#     fuzz = None
#     ctrl = None
#     FUZZY_AVAILABLE = False
#     logger.warning("scikit-fuzzy not installed. Fuzzy predictor disabled.")
try:
    import skfuzzy as fuzz
    from skfuzzy import control as ctrl
    FUZZY_AVAILABLE = True
except ImportError as e:
    fuzz = None
    ctrl = None
    FUZZY_AVAILABLE = False
    logger.warning(f"scikit-fuzzy not installed. Fuzzy predictor disabled. Reason: {e}")
except Exception as e:
    fuzz = None
    ctrl = None
    FUZZY_AVAILABLE = False
    logger.error(f"scikit-fuzzy failed to initialize: {e}")

# ========================
# DEFAULT CONFIGURATION
# ========================

DEFAULT_VARIABLES = [
    # --- PM2.5 (µg/m³) ---
    {
        "name": "pm25", "variable_type": "input", "label": "PM2.5",
        "range_min": 0, "range_max": 500, "resolution": 1, "unit": "µg/m³",
        "membership_sets": [
            {"label": "good", "type": "trimf", "params": [0, 0, 12]},
            {"label": "moderate", "type": "trimf", "params": [10, 25, 55]},
            {"label": "unhealthy_sensitive", "type": "trimf", "params": [35, 55, 150]},
            {"label": "unhealthy", "type": "trimf", "params": [55, 150, 250]},
            {"label": "very_unhealthy", "type": "trimf", "params": [150, 250, 350]},
            {"label": "hazardous", "type": "trapmf", "params": [250, 350, 500, 500]},
        ]
    },
    # --- PM10 (µg/m³) ---
    {
        "name": "pm10", "variable_type": "input", "label": "PM10",
        "range_min": 0, "range_max": 600, "resolution": 1, "unit": "µg/m³",
        "membership_sets": [
            {"label": "good", "type": "trimf", "params": [0, 0, 50]},
            {"label": "moderate", "type": "trimf", "params": [30, 75, 150]},
            {"label": "unhealthy_sensitive", "type": "trimf", "params": [75, 150, 250]},
            {"label": "unhealthy", "type": "trimf", "params": [150, 250, 350]},
            {"label": "very_unhealthy", "type": "trimf", "params": [250, 350, 420]},
            {"label": "hazardous", "type": "trapmf", "params": [350, 420, 600, 600]},
        ]
    },
    # --- CO (ppm) ---
    {
        "name": "co", "variable_type": "input", "label": "CO",
        "range_min": 0, "range_max": 50, "resolution": 0.1, "unit": "ppm",
        "membership_sets": [
            {"label": "low", "type": "trimf", "params": [0, 0, 5]},
            {"label": "moderate", "type": "trimf", "params": [3, 7, 10]},
            {"label": "high", "type": "trimf", "params": [5, 10, 20]},
            {"label": "very_high", "type": "trapmf", "params": [10, 20, 50, 50]},
        ]
    },
    # --- NO2 (ppb) ---
    {
        "name": "no2", "variable_type": "input", "label": "NO₂",
        "range_min": 0, "range_max": 200, "resolution": 1, "unit": "ppb",
        "membership_sets": [
            {"label": "low", "type": "trimf", "params": [0, 0, 40]},
            {"label": "moderate", "type": "trimf", "params": [30, 60, 80]},
            {"label": "high", "type": "trimf", "params": [60, 100, 150]},
            {"label": "very_high", "type": "trapmf", "params": [100, 150, 200, 200]},
        ]
    },
    # --- AQI output ---
    {
        "name": "aqi", "variable_type": "output", "label": "AQI",
        "range_min": 0, "range_max": 500, "resolution": 1, "unit": "",
        "membership_sets": [
            {"label": "good", "type": "trimf", "params": [0, 0, 50]},
            {"label": "moderate", "type": "trimf", "params": [25, 75, 100]},
            {"label": "unhealthy_sensitive", "type": "trimf", "params": [50, 125, 150]},
            {"label": "unhealthy", "type": "trimf", "params": [100, 175, 200]},
            {"label": "very_unhealthy", "type": "trimf", "params": [150, 250, 300]},
            {"label": "hazardous", "type": "trapmf", "params": [200, 300, 500, 500]},
        ]
    },
]

DEFAULT_RULES = [
    # --- PM2.5-driven rules (primary driver) ---
    {"antecedents": [{"var": "pm25", "set": "good"}, {"var": "co", "set": "low"}, {"var": "no2", "set": "low"}], "operator": "and", "consequent": {"var": "aqi", "set": "good"}},
    {"antecedents": [{"var": "pm25", "set": "good"}], "operator": "and", "consequent": {"var": "aqi", "set": "good"}},
    {"antecedents": [{"var": "pm25", "set": "moderate"}, {"var": "co", "set": "low"}, {"var": "no2", "set": "low"}], "operator": "and", "consequent": {"var": "aqi", "set": "moderate"}},
    {"antecedents": [{"var": "pm25", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "moderate"}},
    {"antecedents": [{"var": "pm25", "set": "unhealthy_sensitive"}, {"var": "co", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "pm25", "set": "unhealthy_sensitive"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "pm25", "set": "unhealthy"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "pm25", "set": "very_unhealthy"}], "operator": "and", "consequent": {"var": "aqi", "set": "very_unhealthy"}},
    {"antecedents": [{"var": "pm25", "set": "hazardous"}], "operator": "and", "consequent": {"var": "aqi", "set": "hazardous"}},
    # --- CO-boosted rules ---
    {"antecedents": [{"var": "co", "set": "high"}, {"var": "pm25", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "co", "set": "high"}, {"var": "pm25", "set": "unhealthy_sensitive"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "co", "set": "very_high"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "co", "set": "very_high"}, {"var": "pm25", "set": "unhealthy"}], "operator": "and", "consequent": {"var": "aqi", "set": "very_unhealthy"}},
    # --- NO2-boosted rules ---
    {"antecedents": [{"var": "no2", "set": "high"}, {"var": "pm25", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "no2", "set": "high"}, {"var": "pm25", "set": "unhealthy_sensitive"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "no2", "set": "very_high"}, {"var": "pm25", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "no2", "set": "very_high"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    # --- PM10 influence ---
    {"antecedents": [{"var": "pm10", "set": "unhealthy"}, {"var": "pm25", "set": "good"}], "operator": "and", "consequent": {"var": "aqi", "set": "moderate"}},
    {"antecedents": [{"var": "pm10", "set": "unhealthy"}, {"var": "pm25", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "pm10", "set": "hazardous"}, {"var": "pm25", "set": "unhealthy_sensitive"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy"}},
    {"antecedents": [{"var": "pm10", "set": "hazardous"}, {"var": "pm25", "set": "unhealthy"}], "operator": "and", "consequent": {"var": "aqi", "set": "very_unhealthy"}},
    # --- Catch-all: if all else unknown, use PM10 ---
    {"antecedents": [{"var": "pm10", "set": "good"}], "operator": "and", "consequent": {"var": "aqi", "set": "good"}},
    {"antecedents": [{"var": "pm10", "set": "moderate"}], "operator": "and", "consequent": {"var": "aqi", "set": "moderate"}},
    {"antecedents": [{"var": "pm10", "set": "unhealthy_sensitive"}], "operator": "and", "consequent": {"var": "aqi", "set": "unhealthy_sensitive"}},
    {"antecedents": [{"var": "pm10", "set": "very_unhealthy"}], "operator": "and", "consequent": {"var": "aqi", "set": "very_unhealthy"}},
    {"antecedents": [{"var": "pm10", "set": "hazardous"}], "operator": "and", "consequent": {"var": "aqi", "set": "hazardous"}},
]


def seed_fuzzy_config():
    """
    Auto-seed default fuzzy config into the database if not already present.
    Called on application startup.
    """
    from .models import FuzzyVariableConfig, FuzzyRuleConfig

    # Check if variables already seeded
    existing_vars = FuzzyVariableConfig.objects().count()
    if existing_vars == 0:
        logger.info("[FuzzyConfig] Seeding default variable configurations...")
        for var_data in DEFAULT_VARIABLES:
            FuzzyVariableConfig(
                name=var_data["name"],
                variable_type=var_data["variable_type"],
                label=var_data["label"],
                range_min=var_data["range_min"],
                range_max=var_data["range_max"],
                resolution=var_data["resolution"],
                unit=var_data.get("unit", ""),
                membership_sets=var_data["membership_sets"]
            ).save()
        logger.info(f"[FuzzyConfig] Seeded {len(DEFAULT_VARIABLES)} variable configurations")
    else:
        logger.debug(f"[FuzzyConfig] Variables already seeded ({existing_vars} found)")

    # Check if rules already seeded
    existing_rules = FuzzyRuleConfig.objects().count()
    if existing_rules == 0:
        logger.info("[FuzzyConfig] Seeding default fuzzy rules...")
        FuzzyRuleConfig(
            rules=DEFAULT_RULES,
            rule_count=len(DEFAULT_RULES),
            version=1
        ).save()
        logger.info(f"[FuzzyConfig] Seeded {len(DEFAULT_RULES)} fuzzy rules")
    else:
        logger.debug(f"[FuzzyConfig] Rules already seeded ({existing_rules} found)")


def get_fuzzy_config():
    """
    Load fuzzy config from database.
    Falls back to hardcoded defaults if no DB config exists.

    Returns:
        tuple: (variables_dict, rules_list)
    """
    from .models import FuzzyVariableConfig, FuzzyRuleConfig

    # Load variables from DB
    var_docs = FuzzyVariableConfig.objects()
    if var_docs.count() > 0:
        variables = {}
        for doc in var_docs:
            variables[doc.name] = {
                "type": doc.variable_type,
                "range_min": doc.range_min,
                "range_max": doc.range_max,
                "resolution": doc.resolution,
                "membership_sets": doc.membership_sets,
            }
    else:
        # Fall back to defaults
        variables = {}
        for var_data in DEFAULT_VARIABLES:
            variables[var_data["name"]] = {
                "type": var_data["variable_type"],
                "range_min": var_data["range_min"],
                "range_max": var_data["range_max"],
                "resolution": var_data["resolution"],
                "membership_sets": var_data["membership_sets"],
            }

    # Load rules from DB
    rule_doc = FuzzyRuleConfig.objects().first()
    if rule_doc:
        rules = rule_doc.rules
    else:
        rules = DEFAULT_RULES

    return variables, rules


def get_mf_func(mf_type):
    """
    Get the skfuzzy membership function by type name.
    """
    if mf_type == "trimf":
        return fuzz.trimf
    elif mf_type == "trapmf":
        return fuzz.trapmf
    elif mf_type == "gaussmf":
        return fuzz.gaussmf
    elif mf_type == "gbellmf":
        return fuzz.gbellmf
    elif mf_type == "sigmf":
        return fuzz.sigmf
    else:
        return fuzz.trimf  # Default


def _build_fuzzy_system(variables=None, rules=None):
    """
    Build the Mamdani fuzzy inference system for AQI prediction.

    Args:
        variables (dict, optional): Variable configs from DB. None = use module-level.
        rules (list, optional): Rule configs from DB. None = use module-level.

    Returns:
        simulation: skfuzzy ControlSystemSimulation (or None if unavailable)
        vars_tuple: (pm25, pm10, co, no2, aqi) skfuzzy objects
    """
    if not FUZZY_AVAILABLE:
        return None, None

    # Load from DB if not provided
    if variables is None or rules is None:
        db_vars, db_rules = get_fuzzy_config()
        if variables is None:
            variables = db_vars
        if rules is None:
            rules = db_rules

    # ========================
    # INPUT VARIABLES
    # ========================

    ante_objects = {}

    for var_name in ["pm25", "pm10", "co", "no2"]:
        var_cfg = variables.get(var_name, {})
        rmin = var_cfg.get("range_min", 0)
        rmax = var_cfg.get("range_max", 500)
        res = var_cfg.get("resolution", 1)

        # Recreate universe for each variable to avoid skfuzzy reuse issues
        universe = np.arange(rmin, rmax + res, res)
        ante = ctrl.Antecedent(universe, var_name)

        for mf in var_cfg.get("membership_sets", []):
            label = mf["label"]
            mf_type = mf.get("type", "trimf")
            params = mf.get("params", [0, 0, 50])
            func = get_mf_func(mf_type)
            ante[label] = func(ante.universe, params)

        ante_objects[var_name] = ante

    # ========================
    # OUTPUT VARIABLE
    # ========================

    aqi_cfg = variables.get("aqi", {})
    aqi_rmin = aqi_cfg.get("range_min", 0)
    aqi_rmax = aqi_cfg.get("range_max", 500)
    aqi_res = aqi_cfg.get("resolution", 1)
    aqi_universe = np.arange(aqi_rmin, aqi_rmax + aqi_res, aqi_res)
    aqi = ctrl.Consequent(aqi_universe, 'aqi')

    for mf in aqi_cfg.get("membership_sets", []):
        label = mf["label"]
        mf_type = mf.get("type", "trimf")
        params = mf.get("params", [0, 0, 50])
        func = get_mf_func(mf_type)
        aqi[label] = func(aqi.universe, params)

    aqi.defuzzify_method = 'centroid'

    # ========================
    # BUILD RULES FROM CONFIG
    # ========================

    rule_objects = []
    for rule_data in rules:
        ants = rule_data.get("antecedents", [])
        cons = rule_data.get("consequent", {})

        if not ants or not cons:
            continue

        # Build antecedent expression
        ant_expr = None
        for ant in ants:
            var_name = ant.get("var", "")
            set_name = ant.get("set", "")
            if var_name not in ante_objects:
                continue
            ant_cond = ante_objects[var_name][set_name]
            if ant_expr is None:
                ant_expr = ant_cond
            else:
                ant_expr = ant_expr & ant_cond  # All combined with AND

        if ant_expr is None:
            continue

        # Build consequent
        cons_var_name = cons.get("var", "aqi")
        cons_set_name = cons.get("set", "good")
        if cons_var_name == "aqi":
            cons_expr = aqi[cons_set_name]
        elif cons_var_name in ante_objects:
            cons_expr = ante_objects[cons_var_name][cons_set_name]
        else:
            continue

        rule_objects.append(ctrl.Rule(ant_expr, cons_expr))

    if not rule_objects:
        logger.warning("[FuzzyConfig] No valid rules built from config!")
        return None, None

    system = ctrl.ControlSystem(rule_objects)
    simulation = ctrl.ControlSystemSimulation(system)

    return simulation, (ante_objects.get("pm25"), ante_objects.get("pm10"),
                        ante_objects.get("co"), ante_objects.get("no2"), aqi)


# Build the system at module load
fuzzy_sim, fuzzy_vars = _build_fuzzy_system()


def rebuild_fuzzy_system():
    """
    Rebuild the fuzzy system from the current DB config.
    Called after config is updated via the API.
    """
    global fuzzy_sim, fuzzy_vars
    fuzzy_sim, fuzzy_vars = _build_fuzzy_system()
    if fuzzy_sim is not None:
        logger.info("[FuzzyConfig] Fuzzy system rebuilt successfully from DB config")
    else:
        logger.warning("[FuzzyConfig] Fuzzy system rebuild failed")
    return fuzzy_sim is not None


def get_aqi_category(aqi_val):
    """Map AQI value to category label."""
    if aqi_val <= 50:
        return "Good"
    elif aqi_val <= 100:
        return "Moderate"
    elif aqi_val <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi_val <= 200:
        return "Unhealthy"
    elif aqi_val <= 300:
        return "Very Unhealthy"
    else:
        return "Hazardous"


def predict_aqi_fuzzy(pm25_val, pm10_val, co_val, no2_val, hours_ahead=24):
    """
    Predict AQI using fuzzy logic inference.

    Args:
        pm25_val (float): PM2.5 concentration in µg/m³
        pm10_val (float): PM10 concentration in µg/m³
        co_val (float): CO concentration in ppm
        no2_val (float): NO2 concentration in ppb
        hours_ahead (int): Number of hours to predict ahead (1-72)

    Returns:
        dict: {
            'predicted_aqi': [int, ...],
            'predicted_aqi_category': [str, ...],
            'confidence_intervals': [{lower, upper}, ...],
            'confidence_level': str,
            'base_sensor_aqi': int
        }
        or None if fuzzy logic unavailable
    """
    if not FUZZY_AVAILABLE or fuzzy_sim is None:
        logger.warning("Fuzzy logic system not available")
        return None

    try:
        # Clamp inputs to valid ranges
        pm25_val = max(0, min(500, pm25_val or 0))
        pm10_val = max(0, min(600, pm10_val or 0))
        co_val = max(0, min(50, co_val or 0))
        no2_val = max(0, min(200, no2_val or 0))

        # Run fuzzy inference for current AQI
        fuzzy_sim.input['pm25'] = pm25_val
        fuzzy_sim.input['pm10'] = pm10_val
        fuzzy_sim.input['co'] = co_val
        fuzzy_sim.input['no2'] = no2_val
        fuzzy_sim.compute()

        base_aqi = int(round(fuzzy_sim.output['aqi']))

        # Generate forward predictions with gradual decay/trend
        predicted_aqi = []
        predicted_categories = []
        confidence_intervals = []

        # Estimate trend: higher pollutants = more likely to stay high or worsen
        trend_factor = 1.0
        if pm25_val > 100 or co_val > 10 or no2_val > 80:
            trend_factor = 1.0  # Stay elevated
        elif pm25_val < 30 and co_val < 5 and no2_val < 40:
            trend_factor = 0.8  # Likely improving
        else:
            trend_factor = 0.9  # Slight improvement

        for h in range(hours_ahead):
            # Simulate gradual change over time
            hour_factor = 1.0 - (h / hours_ahead) * (1 - trend_factor)
            noise = np.random.normal(0, 5)
            pred = int(round(base_aqi * hour_factor + noise))
            pred = max(0, min(500, pred))

            predicted_aqi.append(pred)
            predicted_categories.append(get_aqi_category(pred))

            margin = max(5, int(pred * 0.12))
            confidence_intervals.append({
                'lower': max(0, pred - margin),
                'upper': min(500, pred + margin)
            })

        # Determine confidence level based on input quality
        if pm25_val > 0 and pm10_val > 0:
            confidence = 'high'
        elif pm25_val > 0:
            confidence = 'medium'
        else:
            confidence = 'low'

        return {
            'predicted_aqi': predicted_aqi,
            'predicted_aqi_category': predicted_categories,
            'confidence_intervals': confidence_intervals,
            'confidence_level': confidence,
            'base_sensor_aqi': base_aqi,
            'method': 'fuzzy_logic',
            'inputs': {
                'pm25': pm25_val,
                'pm10': pm10_val,
                'co': co_val,
                'no2': no2_val,
            }
        }

    except Exception as e:
        logger.error(f"Fuzzy prediction error: {str(e)}")
        return None
