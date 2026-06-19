"""
Fine Pricing Configuration
Centralized pricing for all violation types
Based on PEQS (Pakistan Environmental Quality Standards)

This module provides helper functions for fine calculations.
Actual penalty values are now stored in the database via FineConfiguration model.
"""

from .models import FineConfiguration
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Default values (used only for seeding if database is empty)
DEFAULT_BASE_PENALTIES = {
    'pm25_exceeded': 50000,
    'pm10_exceeded': 30000,
    'co_exceeded': 25000,
    'no2_exceeded': 35000,
    'voc_exceeded': 40000,
    'license_expired': 100000,
    'sensor_offline': 20000,
    'data_tampering': 200000,
    'unauthorized_discharge': 150000,
    'aqi_deviation': 100000,
    'other': 25000
}

DEFAULT_SEVERITY_MULTIPLIERS = {
    'minor': 1.0,
    'moderate': 1.5,
    'major': 2.0,
    'critical': 3.0
}

# Backward compatibility - will be populated from database
BASE_PENALTIES = {}
SEVERITY_MULTIPLIERS = {}

def initialize_default_penalties():
    """Initialize default penalties in database if they don't exist"""
    for violation_type, amount in DEFAULT_BASE_PENALTIES.items():
        try:
            config = FineConfiguration.objects.get(violation_type=violation_type)
            # Update in-memory cache
            BASE_PENALTIES[violation_type] = config.base_penalty
        except FineConfiguration.DoesNotExist:
            # Create default configuration
            config = FineConfiguration(
                violation_type=violation_type,
                base_penalty=amount,
                severity_multipliers=DEFAULT_SEVERITY_MULTIPLIERS.copy(),
                currency='PKR',
                description=f'Default penalty for {violation_type}'
            )
            config.save()
            BASE_PENALTIES[violation_type] = amount
    
    SEVERITY_MULTIPLIERS.update(DEFAULT_SEVERITY_MULTIPLIERS)
    logger.info("Fine configuration initialized from database")


def load_penalties_from_db():
    """Load all penalty configurations from database into memory"""
    try:
        configs = FineConfiguration.objects.filter(is_active=True)
        for config in configs:
            BASE_PENALTIES[config.violation_type] = config.base_penalty
            if config.severity_multipliers:
                SEVERITY_MULTIPLIERS.update(config.severity_multipliers)
        logger.info(f"Loaded {len(configs)} fine configurations from database")
    except Exception as e:
        logger.error(f"Error loading penalties from database: {str(e)}")


# Duration multipliers (based on threshold exceedance percentage)
def get_duration_multiplier(threshold_percentage):
    """Get multiplier based on how much threshold was exceeded"""
    if threshold_percentage > 200:
        return 2.0
    elif threshold_percentage > 150:
        return 1.5
    elif threshold_percentage > 125:
        return 1.25
    else:
        return 1.0

# Repeat offense multipliers
def get_repeat_offense_multiplier(prior_violations_count):
    """Get multiplier based on number of prior violations"""
    if prior_violations_count >= 3:
        return 1.5
    elif prior_violations_count >= 2:
        return 1.2
    else:
        return 1.0


# Payment settings
PAYMENT_DUE_DAYS = 30  # Days until payment is due
CURRENCY = 'PKR'

# Late fee settings (optional enhancement)
LATE_FEE_PERCENTAGE = 2.0  # 2% per month
LATE_FEE_GRACE_PERIOD_DAYS = 7  # Grace period before late fees apply


def calculate_fine(violation_type, severity_level='minor', threshold_percentage=0, prior_violations=0):
    """
    Calculate fine amount based on violation details
    
    Args:
        violation_type: Type of violation (e.g., 'pm25_exceeded')
        severity_level: Severity ('minor', 'moderate', 'major', 'critical')
        threshold_percentage: How much threshold was exceeded (%)
        prior_violations: Number of prior violations
    
    Returns:
        dict: Fine calculation breakdown
    """
    # Ensure penalties are loaded
    if not BASE_PENALTIES:
        load_penalties_from_db()
    
    # Get base penalty
    base_penalty = BASE_PENALTIES.get(violation_type, BASE_PENALTIES.get('other', 25000))
    
    # Get multipliers
    severity_multiplier = SEVERITY_MULTIPLIERS.get(severity_level, 1.0)
    duration_multiplier = get_duration_multiplier(threshold_percentage)
    repeat_multiplier = get_repeat_offense_multiplier(prior_violations)
    
    # Calculate final amount
    calculated_penalty = base_penalty * severity_multiplier * duration_multiplier * repeat_multiplier
    penalty_amount = round(calculated_penalty / 1000) * 1000  # Round to nearest 1000
    
    return {
        'base_penalty': base_penalty,
        'severity_multiplier': severity_multiplier,
        'duration_multiplier': duration_multiplier,
        'repeat_offense_multiplier': repeat_multiplier,
        'calculated_penalty': calculated_penalty,
        'penalty_amount': penalty_amount,
        'currency': CURRENCY
    }


def update_base_penalty(violation_type, new_amount, user_id=None):
    """
    Update base penalty for a violation type in database
    
    Args:
        violation_type: Type of violation
        new_amount: New penalty amount in PKR
        user_id: User ID who made the change (for audit trail)
    
    Returns:
        bool: True if updated successfully
    """
    try:
        config = FineConfiguration.objects.get(violation_type=violation_type)
        config.base_penalty = new_amount
        if user_id:
            config.updated_by = user_id
        config.save()
        
        # Update in-memory cache
        BASE_PENALTIES[violation_type] = new_amount
        
        logger.info(f"Updated penalty for {violation_type} to {new_amount} by {user_id}")
        return True
    except FineConfiguration.DoesNotExist:
        logger.error(f"Violation type not found: {violation_type}")
        return False
    except Exception as e:
        logger.error(f"Error updating penalty for {violation_type}: {str(e)}")
        return False


def get_all_penalties():
    """Get all current penalty configurations from database"""
    try:
        configs = FineConfiguration.objects.filter(is_active=True)
        penalties = {}
        severity_multipliers = {}
        
        for config in configs:
            penalties[config.violation_type] = config.base_penalty
            if config.severity_multipliers:
                severity_multipliers.update(config.severity_multipliers)
        
        # If no configs in database, use defaults
        if not penalties:
            penalties = DEFAULT_BASE_PENALTIES.copy()
            severity_multipliers = DEFAULT_SEVERITY_MULTIPLIERS.copy()
        
        return {
            'base_penalties': penalties,
            'severity_multipliers': severity_multipliers or DEFAULT_SEVERITY_MULTIPLIERS.copy(),
            'payment_due_days': PAYMENT_DUE_DAYS,
            'currency': CURRENCY
        }
    except Exception as e:
        logger.error(f"Error getting penalties: {str(e)}")
        # Return defaults as fallback
        return {
            'base_penalties': DEFAULT_BASE_PENALTIES.copy(),
            'severity_multipliers': DEFAULT_SEVERITY_MULTIPLIERS.copy(),
            'payment_due_days': PAYMENT_DUE_DAYS,
            'currency': CURRENCY
        }
