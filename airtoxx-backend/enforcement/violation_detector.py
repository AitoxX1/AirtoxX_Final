import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler

from telemetry.models import GasReading
from .models import ViolationTicket
from .peqs_utils import get_threshold_map

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()

def check_and_create_violation_tickets():
    try:
        cutoff = datetime.utcnow() - timedelta(minutes=5)
        readings = GasReading.objects(
            timestamp__gte=cutoff,
            violation_severity__nin=['none']
        )

        # Load PEQS thresholds from DB for accurate ticket metadata
        peqs_thresholds = get_threshold_map()

        print(f"[VIOLATION-DETECTOR] Found {readings.count()} readings with violations in last 5 min")
        ticket_count = 0
        for reading in readings:
            already_created = reading.metadata.get('violation_ticket_created', False)
            if already_created:
                print(f"[VIOLATION-DETECTOR] SKIP reading {reading.id[:8]}: already processed")
                continue

            print(f"[VIOLATION-DETECTOR] Processing reading {reading.id[:8]} — violations={reading.violations}, severity={reading.violation_severity}, facility={reading.facility_id[:8] if reading.facility_id else 'None'}...")

            # Map short violation names to full violation types
            violation_type_map = {
                'pm25': 'pm25_exceeded',
                'pm10': 'pm10_exceeded',
                'co': 'co_exceeded',
                'no2': 'no2_exceeded',
                'voc': 'voc_exceeded'
            }

            for violation_short in reading.violations:
                # Convert short name to full violation type
                violation_type = violation_type_map.get(violation_short, 'other')
                
                facility_id = reading.facility_id
                if not facility_id:
                    print(f"[VIOLATION-DETECTOR] SKIP {violation_short}: no facility_id on reading")
                    continue

                existing = ViolationTicket.objects(
                    facility_id=facility_id,
                    violation_type=violation_type,
                    status__in=['open', 'under_review']
                ).first()
                if existing:
                    print(f"[VIOLATION-DETECTOR] DEDUP {violation_type}: existing ticket {existing.ticket_number} (status={existing.status}) — skipping")
                    continue

                severity_map = {
                    'critical': 'critical',
                    'major': 'major',
                    'moderate': 'moderate',
                    'minor': 'minor',
                    'none': 'minor'
                }
                severity = severity_map.get(reading.violation_severity, 'minor')

                ticket_number = f"AUTO-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{reading.id[:6]}-{violation_short}"
                
                # Get the actual reading value for this violation type
                violation_reading = 0
                if violation_short == 'pm25':
                    violation_reading = getattr(reading, 'pm25', 0) or 0
                elif violation_short == 'pm10':
                    violation_reading = getattr(reading, 'pm10', 0) or 0
                elif violation_short == 'co':
                    violation_reading = getattr(reading, 'mq7_co', 0) or 0
                elif violation_short == 'no2':
                    violation_reading = getattr(reading, 'mq135_no2', 0) or 0
                elif violation_short == 'voc':
                    violation_reading = getattr(reading, 'voc', 0) or 0

                # Get the configured PEQS threshold for this pollutant
                threshold_limit = peqs_thresholds.get(violation_short, 0)
                threshold_pct = round((violation_reading / threshold_limit) * 100, 1) if threshold_limit > 0 else 0

                print(f"[VIOLATION-DETECTOR] CREATING ticket: {violation_type} — reading={violation_reading}, threshold={threshold_limit}, pct={threshold_pct}%, severity={severity}")

                ticket = ViolationTicket(
                    ticket_number=ticket_number,
                    violation_type=violation_type,
                    facility_id=facility_id,
                    facility_name=reading.facility_name or 'Unknown',
                    organization_id=reading.organization_id or '',
                    sensor_node_id=reading.sensor_node_id or reading.device_id,
                    violation_date=reading.timestamp or datetime.utcnow(),
                    violation_reading=violation_reading,
                    threshold_value=threshold_limit,
                    threshold_percentage=threshold_pct,
                    peqs_standard="PEQS 2024 - Configurable",
                    peqs_limit_value=threshold_limit,
                    severity_level=severity,
                    status='open',
                    detected_at=reading.timestamp or datetime.utcnow(),
                    penalty_amount=0,
                    metadata={
                        'source': 'auto_detected',
                        'source_reading_id': reading.id,
                        'violation_parameters': reading.violations,
                        'reading_timestamp': reading.timestamp.isoformat() if reading.timestamp else None
                    }
                )
                ticket.save()
                print(f"[VIOLATION-DETECTOR] ✓ Ticket CREATED: {ticket.ticket_number} (id={ticket.id[:8]}...)")

                # Calculate and apply fine
                from .fine_config import calculate_fine, get_repeat_offense_multiplier
                prior_count = ViolationTicket.objects(
                    facility_id=facility_id,
                    status__in=['resolved', 'closed', 'appealed']
                ).count()
                
                fine = calculate_fine(
                    violation_type=violation_type,
                    severity_level=severity,
                    threshold_percentage=threshold_pct,
                    prior_violations=prior_count
                )
                
                ticket.base_penalty = fine['base_penalty']
                ticket.severity_multiplier = fine['severity_multiplier']
                ticket.duration_multiplier = fine['duration_multiplier']
                ticket.repeat_offense_multiplier = fine['repeat_offense_multiplier']
                ticket.calculated_penalty = fine['calculated_penalty']
                ticket.penalty_amount = fine['penalty_amount']
                ticket.penalty_currency = fine['currency']
                ticket.penalty_reason = f"Auto-detected {violation_type.replace('_', ' ')} — reading {violation_reading} exceeds threshold {threshold_limit}"
                ticket.payment_status = 'pending'
                ticket.payment_due_date = datetime.utcnow() + timedelta(days=30)
                ticket.save()
                
                print(f"[VIOLATION-DETECTOR] Fine calculated: PKR {fine['penalty_amount']:,} (base={fine['base_penalty']} × sev={fine['severity_multiplier']} × dur={fine['duration_multiplier']} × rep={fine['repeat_offense_multiplier']})")

                # Add to status history
                ticket.status_history = [{
                    'timestamp': datetime.utcnow().isoformat(),
                    'status': 'open',
                    'changed_by': 'system',
                    'notes': 'Auto-detected violation from sensor reading'
                }]
                ticket.save()

                # Send email notification to organization
                try:
                    from .email_notifications import send_violation_notification
                    if ticket.organization_id:
                        send_violation_notification(ticket.organization_id, ticket)
                except Exception as email_err:
                    print(f"[VIOLATION-DETECTOR] Email notification failed: {email_err}")

                ticket_count += 1

            reading.metadata['violation_ticket_created'] = True
            reading.save()

        if ticket_count > 0:
            logger.info(f"Automatically created {ticket_count} PEQS violation tickets")

    except Exception as e:
        logger.error(f"Violation detection error: {str(e)}")


def check_aqi_deviation_violations():
    """
    Periodic check for AQI deviation anomalies.
    Catches readings where sensor AQI deviates significantly from IQAir reference AQI.
    This is a safety net — most AQI tickets are created in real-time from hardware_sensor_data,
    but this catches any readings that were missed (e.g., IQAir unavailable during real-time path).
    """
    try:
        cutoff = datetime.utcnow() - timedelta(minutes=5)
        readings = GasReading.objects(
            timestamp__gte=cutoff,
            aqi_deviation_pct__gte=30
        )

        print(f"[AQI-DEVIATION-DETECTOR] Found {readings.count()} readings with aqi_deviation_pct >= 30% in last 5 min")
        ticket_count = 0
        for reading in readings:
            # Skip if already processed (real-time path may have already created a ticket)
            already_created = reading.metadata.get('violation_ticket_created', False) or \
                             reading.metadata.get('aqi_deviation_ticket_created', False)
            if already_created:
                print(f"[AQI-DEVIATION-DETECTOR] SKIP reading {reading.id[:8]}: already processed")
                continue

            facility_id = reading.facility_id
            if not facility_id:
                print(f"[AQI-DEVIATION-DETECTOR] SKIP reading {reading.id[:8]}: no facility_id")
                continue

            deviation_pct = reading.aqi_deviation_pct
            sensor_aqi = reading.aqi
            iqair_aqi = reading.iqair_aqi

            # Determine severity based on deviation
            if deviation_pct > 50:
                severity = 'critical'
            elif deviation_pct > 30:
                severity = 'major'
            else:
                severity = 'moderate'

            # Check for existing open ticket for this facility
            existing_ticket = ViolationTicket.objects(
                facility_id=facility_id,
                violation_type='aqi_deviation',
                status__in=['open', 'under_review']
            ).first()
            if existing_ticket:
                print(f"[AQI-DEVIATION-DETECTOR] DEDUP: existing ticket {existing_ticket.ticket_number} for facility — skipping")
                continue

            ticket_number = f"AUTO-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{reading.id[:6]}-aqid"

            prior_count = ViolationTicket.objects(
                facility_id=facility_id,
                status__in=['resolved', 'closed', 'appealed']
            ).count()

            from .fine_config import calculate_fine
            fine = calculate_fine(
                violation_type='aqi_deviation',
                severity_level=severity,
                threshold_percentage=deviation_pct,
                prior_violations=prior_count
            )

            print(f"[AQI-DEVIATION-DETECTOR] CREATING ticket: deviation={deviation_pct}%, sensor={sensor_aqi}, iqair={iqair_aqi}, severity={severity}")

            ticket = ViolationTicket(
                ticket_number=ticket_number,
                violation_type='aqi_deviation',
                facility_id=facility_id,
                facility_name=reading.facility_name or 'Unknown',
                organization_id=reading.organization_id or '',
                sensor_node_id=reading.sensor_node_id or reading.device_id,
                violation_date=reading.timestamp or datetime.utcnow(),
                violation_reading=sensor_aqi,
                threshold_value=iqair_aqi,
                threshold_percentage=deviation_pct,
                peqs_standard="IQAir Reference AQI Deviation",
                peqs_limit_value=iqair_aqi,
                severity_level=severity,
                status='open',
                detected_at=reading.timestamp or datetime.utcnow(),
                penalty_amount=0,
                metadata={
                    'source': 'auto_detected',
                    'source_reading_id': reading.id,
                    'sensor_aqi': sensor_aqi,
                    'iqair_aqi': iqair_aqi,
                    'deviation_pct': deviation_pct,
                    'reading_timestamp': reading.timestamp.isoformat() if reading.timestamp else None
                }
            )
            ticket.save()

            # Set fine details
            ticket.base_penalty = fine['base_penalty']
            ticket.severity_multiplier = fine['severity_multiplier']
            ticket.duration_multiplier = fine['duration_multiplier']
            ticket.repeat_offense_multiplier = fine['repeat_offense_multiplier']
            ticket.calculated_penalty = fine['calculated_penalty']
            ticket.penalty_amount = fine['penalty_amount']
            ticket.penalty_currency = fine['currency']
            ticket.penalty_reason = f"AQI Deviation: sensor AQI {sensor_aqi} vs IQAir AQI {iqair_aqi} ({deviation_pct}% deviation)"
            ticket.payment_status = 'pending'
            ticket.payment_due_date = datetime.utcnow() + timedelta(days=30)
            ticket.status_history = [{
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'open',
                'changed_by': 'system',
                'notes': f'Auto-detected AQI deviation anomaly \u2014 {deviation_pct}% deviation from IQAir reference'
            }]
            ticket.save()

            print(f"[AQI-DEVIATION-DETECTOR] \u2713 Ticket CREATED: {ticket.ticket_number} (id={ticket.id[:8]}...)")
            print(f"[AQI-DEVIATION-DETECTOR] Fine calculated: PKR {fine['penalty_amount']:,} (base={fine['base_penalty']} \u00d7 sev={fine['severity_multiplier']} \u00d7 dur={fine['duration_multiplier']} \u00d7 rep={fine['repeat_offense_multiplier']})")

            # Send email notification
            try:
                from .email_notifications import send_violation_notification
                if ticket.organization_id:
                    send_violation_notification(ticket.organization_id, ticket)
            except Exception as email_err:
                print(f"[AQI-DEVIATION-DETECTOR] Email notification failed: {email_err}")

            # Mark reading as processed
            if not reading.metadata:
                reading.metadata = {}
            reading.metadata['aqi_deviation_ticket_created'] = True
            reading.save()

            ticket_count += 1

        if ticket_count > 0:
            logger.info(f"Automatically created {ticket_count} AQI deviation violation tickets")

    except Exception as e:
        logger.error(f"AQI deviation detection error: {str(e)}")


def start_scheduler():
    try:
        # Check if job already exists to prevent duplicates
        if not scheduler.get_job('violation_detection'):
            scheduler.add_job(
                check_and_create_violation_tickets,
                'interval',
                minutes=5,
                id='violation_detection',
                replace_existing=True,
                next_run_time=datetime.utcnow()
            )
        # Register AQI deviation check
        if not scheduler.get_job('aqi_deviation_detection'):
            scheduler.add_job(
                check_aqi_deviation_violations,
                'interval',
                minutes=5,
                id='aqi_deviation_detection',
                replace_existing=True,
                next_run_time=datetime.utcnow()
            )
        if not scheduler.running:
            scheduler.start()
            logger.info("Violation detection scheduler started (PEQS + AQI Deviation)")
    except Exception as e:
        logger.error(f"Failed to start violation detection scheduler: {str(e)}")


def stop_scheduler():
    try:
        if scheduler.running:
            scheduler.shutdown(wait=False)
            logger.info("Violation detection scheduler stopped")
    except Exception as e:
        logger.error(f"Failed to stop violation detection scheduler: {str(e)}")


# Auto-start the scheduler when this module is imported
start_scheduler()