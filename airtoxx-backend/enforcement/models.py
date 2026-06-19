from mongoengine import Document, StringField, DateTimeField, FloatField, DictField, BooleanField, IntField, ListField, ReferenceField
from datetime import datetime, timedelta
import uuid

class ViolationTicket(Document):
    """Environmental violation tickets for non-compliance"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Ticket information
    ticket_number = StringField(required=True, unique=True, max_length=50)
    
    # Violation details
    violation_type = StringField(
        choices=[
            ('pm25_exceeded', 'PM2.5 Threshold Exceeded'),
            ('pm10_exceeded', 'PM10 Threshold Exceeded'),
            ('co_exceeded', 'CO Threshold Exceeded'),
            ('no2_exceeded', 'NO2 Threshold Exceeded'),
            ('voc_exceeded', 'VOC Threshold Exceeded'),
            ('license_expired', 'Environmental License Expired'),
            ('sensor_offline', 'Sensor Offline'),
            ('data_tampering', 'Data Tampering'),
            ('unauthorized_discharge', 'Unauthorized Discharge'),
            ('aqi_deviation', 'Sensor AQI Deviation Anomaly'),
            ('other', 'Other Violation')
        ],
        required=True
    )
    
    # Related entities
    facility_id = StringField(required=True)
    facility_name = StringField(required=True)
    organization_id = StringField(required=True)
    sensor_node_id = StringField()  # Optional
    
    # Violation data
    violation_date = DateTimeField(required=True)
    violation_reading = FloatField()  # The actual reading that caused violation
    threshold_value = FloatField()  # The threshold that was exceeded
    threshold_percentage = FloatField()  # Percentage above threshold
    
    # PEQS standard reference
    peqs_standard = StringField(max_length=100)
    peqs_limit_value = FloatField()
    
    # Evidence
    evidence_data = DictField(default=dict)  # Sensor readings, photos, etc.
    evidence_files = ListField(StringField(), default=list)  # File paths
    
    # Severity assessment
    severity_level = StringField(
        choices=[
            ('minor', 'Minor Violation'),
            ('moderate', 'Moderate Violation'),
            ('major', 'Major Violation'),
            ('critical', 'Critical Violation')
        ],
        default='minor'
    )
    
    # Impact assessment
    environmental_impact = StringField(
        choices=[
            ('negligible', 'Negligible Impact'),
            ('low', 'Low Impact'),
            ('moderate', 'Moderate Impact'),
            ('high', 'High Impact'),
            ('severe', 'Severe Impact')
        ],
        default='low'
    )
    
    # Health risk assessment
    health_risk_level = StringField(
        choices=[
            ('minimal', 'Minimal Risk'),
            ('low', 'Low Risk'),
            ('moderate', 'Moderate Risk'),
            ('high', 'High Risk'),
            ('extreme', 'Extreme Risk')
        ],
        default='low'
    )
    
    # Ticket status
    status = StringField(
        choices=[
            ('open', 'Open'),
            ('under_review', 'Under Review'),
            ('appealed', 'Appealed'),
            ('resolved', 'Resolved'),
            ('closed', 'Closed'),
            ('escalated', 'Escalated')
        ],
        default='open'
    )
    
    # Penalty calculation (based on PEQS guidelines)
    base_penalty = FloatField(default=0.0)  # Base penalty amount
    severity_multiplier = FloatField(default=1.0)  # Multiplier based on severity
    duration_multiplier = FloatField(default=1.0)  # Multiplier based on violation duration
    repeat_offense_multiplier = FloatField(default=1.0)  # Multiplier for repeat offenses
    
    calculated_penalty = FloatField(default=0.0)  # Final calculated penalty
    
    # Penalty details
    penalty_amount = FloatField(default=0.0)  # Final penalty amount
    penalty_currency = StringField(default='PKR')
    penalty_reason = StringField(max_length=1000, default='')
    
    # Payment information
    payment_status = StringField(
        choices=[
            ('pending', 'Pending'),
            ('partially_paid', 'Partially Paid'),
            ('paid', 'Paid'),
            ('waived', 'Waived'),
            ('disputed', 'Disputed')
        ],
        default='pending'
    )
    
    payment_due_date = DateTimeField()
    payment_date = DateTimeField(null=True)
    payment_amount = FloatField(default=0.0)
    payment_reference = StringField(max_length=100)
    
    # Enforcement actions
    enforcement_actions = ListField(StringField(), default=list)
    corrective_actions = ListField(StringField(), default=list)
    
    # Timeline tracking
    detected_at = DateTimeField(required=True, default=datetime.utcnow)
    issued_at = DateTimeField()
    acknowledged_at = DateTimeField(null=True)
    resolved_at = DateTimeField(null=True)
    closed_at = DateTimeField(null=True)
    
    # Responsible parties
    issued_by = StringField()  # User ID (EPA Authority)
    acknowledged_by = StringField()  # User ID (Facility Owner)
    resolved_by = StringField()  # User ID
    
    # Email notification tracking
    email_sent_at = DateTimeField(null=True)
    email_error = StringField(max_length=500, null=True)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'violation_tickets',
        'indexes': [
            'ticket_number',
            'facility_id',
            'organization_id',
            'violation_type',
            'status',
            'severity_level',
            'violation_date',
            'detected_at',
            'payment_status',
            'issued_by'
        ]
    }
    
    def __str__(self):
        return f"Ticket {self.ticket_number} - {self.violation_type}"
    
    def calculate_penalty(self):
        """Calculate penalty based on PEQS guidelines"""
        # Base penalty amounts (PKR)
        base_penalties = {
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
        
        # Get base penalty
        self.base_penalty = base_penalties.get(self.violation_type, 25000)
        
        # Severity multiplier
        severity_multipliers = {
            'minor': 1.0,
            'moderate': 1.5,
            'major': 2.0,
            'critical': 3.0
        }
        self.severity_multiplier = severity_multipliers.get(self.severity_level, 1.0)
        
        # Duration multiplier (based on how long violation lasted)
        if self.threshold_percentage:
            if self.threshold_percentage > 200:
                self.duration_multiplier = 2.0
            elif self.threshold_percentage > 150:
                self.duration_multiplier = 1.5
            elif self.threshold_percentage > 125:
                self.duration_multiplier = 1.25
            else:
                self.duration_multiplier = 1.0
        
        # Calculate final penalty
        self.calculated_penalty = (
            self.base_penalty * 
            self.severity_multiplier * 
            self.duration_multiplier * 
            self.repeat_offense_multiplier
        )
        
        # Round to nearest 1000
        self.penalty_amount = round(self.calculated_penalty / 1000) * 1000
        
        # Set payment due date (30 days from issue)
        if self.issued_at:
            self.payment_due_date = self.issued_at + timedelta(days=30)
        
        return self.penalty_amount
    
    def is_payment_overdue(self):
        """Check if payment is overdue"""
        if self.payment_status == 'paid':
            return False
        
        if not self.payment_due_date:
            return False
        
        return datetime.utcnow() > self.payment_due_date
    
    def acknowledge_violation(self, user_id):
        """Acknowledge the violation"""
        self.status = 'under_review'
        self.acknowledged_by = user_id
        self.acknowledged_at = datetime.utcnow()
        self.save()
    
    def resolve_violation(self, user_id, resolution_notes=""):
        """Resolve the violation"""
        self.status = 'resolved'
        self.resolved_by = user_id
        self.resolved_at = datetime.utcnow()
        
        if resolution_notes:
            if 'resolution_notes' not in self.metadata:
                self.metadata['resolution_notes'] = []
            self.metadata['resolution_notes'].append({
                'timestamp': datetime.utcnow(),
                'user_id': user_id,
                'notes': resolution_notes
            })
        
        self.save()
    
    def close_ticket(self, user_id):
        """Close the ticket"""
        self.status = 'closed'
        self.closed_at = datetime.utcnow()
        
        if self.payment_status == 'paid':
            self.resolved_by = user_id
            self.resolved_at = datetime.utcnow()
        
        self.save()

class AppealProcess(Document):
    """Appeal process for violation tickets"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Appeal information
    appeal_number = StringField(required=True, unique=True, max_length=50)
    
    # Related ticket
    violation_ticket_id = StringField(required=True)
    ticket_number = StringField(required=True)
    
    # Appellant information
    appellant_id = StringField(required=True)  # User ID
    appellant_name = StringField(required=True)
    appellant_role = StringField(required=True)
    appellant_organization = StringField(required=True)
    
    # Appeal details
    appeal_date = DateTimeField(required=True, default=datetime.utcnow)
    appeal_reason = StringField(required=True, max_length=1000)  # Free text instead of choices
    
    appeal_description = StringField(required=True, max_length=2000)
    requested_action = StringField(
        choices=[
            ('dismiss_ticket', 'Dismiss Ticket Completely'),
            ('reduce_penalty', 'Reduce Penalty Amount'),
            ('extend_payment_deadline', 'Extend Payment Deadline'),
            ('modify_corrective_actions', 'Modify Corrective Actions'),
            ('other', 'Other')
        ],
        default='dismiss_ticket'
    )
    
    # Evidence and documentation
    supporting_evidence = ListField(StringField(), default=list)  # File paths
    witness_statements = ListField(StringField(), default=list)
    expert_reports = ListField(StringField(), default=list)
    
    # Appeal status
    status = StringField(
        choices=[
            ('submitted', 'Submitted'),
            ('under_review', 'Under Review'),
            ('additional_info_requested', 'Additional Info Requested'),
            ('hearing_scheduled', 'Hearing Scheduled'),
            ('in_deliberation', 'In Deliberation'),
            ('decision_made', 'Decision Made'),
            ('closed', 'Closed'),
            ('withdrawn', 'Withdrawn')
        ],
        default='submitted'
    )
    
    # Review process
    review_start_date = DateTimeField(null=True)
    review_completion_date = DateTimeField(null=True)
    hearing_date = DateTimeField(null=True)
    
    # Review committee
    assigned_reviewer_id = StringField()  # User ID
    assigned_reviewer_name = StringField()
    review_committee = ListField(StringField(), default=list)  # User IDs
    
    # Decision
    decision = StringField(
        choices=[
            ('appeal_granted', 'Appeal Granted'),
            ('appeal_partially_granted', 'Appeal Partially Granted'),
            ('appeal_denied', 'Appeal Denied'),
            ('appeal_dismissed', 'Appeal Dismissed'),
            ('remanded_for_reconsideration', 'Remanded for Reconsideration')
        ],
        null=True
    )
    
    decision_reason = StringField(max_length=2000, default='')
    decision_date = DateTimeField(null=True)
    
    # Outcome details
    original_penalty = FloatField()
    revised_penalty = FloatField(null=True)
    penalty_reduction_percentage = FloatField(null=True)
    
    corrective_actions_modified = BooleanField(default=False)
    new_corrective_actions = ListField(StringField(), default=list)
    
    payment_deadline_extended = BooleanField(default=False)
    new_payment_deadline = DateTimeField(null=True)
    
    # Timeline tracking
    submitted_at = DateTimeField(required=True, default=datetime.utcnow)
    reviewed_at = DateTimeField(null=True)
    decided_at = DateTimeField(null=True)
    closed_at = DateTimeField(null=True)
    
    # Communication log
    communication_log = ListField(DictField(), default=list)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'appeal_processes',
        'indexes': [
            'appeal_number',
            'violation_ticket_id',
            'appellant_id',
            'appeal_reason',
            'status',
            'decision',
            'appeal_date',
            'decision_date',
            'assigned_reviewer_id'
        ]
    }
    
    def __str__(self):
        return f"Appeal {self.appeal_number} - {self.ticket_number}"
    
    def submit_appeal(self):
        """Submit the appeal"""
        self.status = 'submitted'
        self.submitted_at = datetime.utcnow()
        self.save()
    
    def assign_reviewer(self, reviewer_id, reviewer_name):
        """Assign a reviewer to the appeal"""
        self.assigned_reviewer_id = reviewer_id
        self.assigned_reviewer_name = reviewer_name
        self.status = 'under_review'
        self.review_start_date = datetime.utcnow()
        self.save()
    
    def request_additional_info(self, request_details):
        """Request additional information from appellant"""
        self.status = 'additional_info_requested'
        
        # Add to communication log
        self.communication_log.append({
            'type': 'info_request',
            'timestamp': datetime.utcnow(),
            'details': request_details,
            'from': 'reviewer',
            'to': 'appellant'
        })
        
        self.save()
    
    def schedule_hearing(self, hearing_date):
        """Schedule a hearing"""
        self.status = 'hearing_scheduled'
        self.hearing_date = hearing_date
        
        # Add to communication log
        self.communication_log.append({
            'type': 'hearing_scheduled',
            'timestamp': datetime.utcnow(),
            'hearing_date': hearing_date,
            'from': 'reviewer',
            'to': 'appellant'
        })
        
        self.save()
    
    def make_decision(self, decision, decision_reason=""):
        """Make a decision on the appeal"""
        self.decision = decision
        self.decision_reason = decision_reason
        self.decision_date = datetime.utcnow()
        self.status = 'decision_made'
        self.decided_at = datetime.utcnow()
        
        # Calculate penalty reduction if applicable
        if decision in ['appeal_granted', 'appeal_partially_granted']:
            if self.original_penalty and self.revised_penalty:
                if self.original_penalty > 0:
                    self.penalty_reduction_percentage = (
                        (self.original_penalty - self.revised_penalty) / self.original_penalty * 100
                    )
        
        self.save()
    
    def close_appeal(self):
        """Close the appeal process"""
        self.status = 'closed'
        self.closed_at = datetime.utcnow()
        self.save()
    
    def get_appeal_timeline(self):
        """Get appeal timeline for reporting"""
        timeline = {
            'submission': self.submitted_at,
            'review_start': self.review_start_date,
            'review_completion': self.review_completion_date,
            'hearing': self.hearing_date,
            'decision': self.decision_date,
            'closure': self.closed_at
        }
        
        # Calculate processing time
        if self.decided_at and self.submitted_at:
            processing_days = (self.decided_at - self.submitted_at).days
            timeline['processing_days'] = processing_days
        
        return timeline

class EnforcementAction(Document):
    """Enforcement actions taken for violations"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Action information
    action_number = StringField(required=True, unique=True, max_length=50)
    
    # Related entities
    violation_ticket_id = StringField(required=True)
    ticket_number = StringField(required=True)
    facility_id = StringField(required=True)
    organization_id = StringField(required=True)
    
    # Action details
    action_type = StringField(
        choices=[
            ('warning', 'Formal Warning'),
            ('fine', 'Monetary Fine'),
            ('suspension', 'License Suspension'),
            ('revocation', 'License Revocation'),
            ('shutdown', 'Facility Shutdown'),
            ('corrective_order', 'Corrective Action Order'),
            ('legal_action', 'Legal Action'),
            ('public_notice', 'Public Notice'),
            ('other', 'Other Action')
        ],
        required=True
    )
    
    action_date = DateTimeField(required=True, default=datetime.utcnow)
    action_reason = StringField(required=True, max_length=2000)
    
    # Action status
    status = StringField(
        choices=[
            ('pending', 'Pending'),
            ('active', 'Active'),
            ('completed', 'Completed'),
            ('suspended', 'Suspended'),
            ('cancelled', 'Cancelled'),
            ('appealed', 'Appealed')
        ],
        default='pending'
    )
    
    # Action details
    fine_amount = FloatField(default=0.0)
    suspension_duration = IntField()  # Days
    shutdown_duration = IntField()  # Days
    
    # Corrective actions required
    corrective_actions_required = ListField(StringField(), default=list)
    corrective_actions_completed = ListField(StringField(), default=list)
    
    # Timeline
    effective_date = DateTimeField()
    completion_date = DateTimeField(null=True)
    deadline_date = DateTimeField(null=True)
    
    # Responsible parties
    issued_by = StringField(required=True)  # User ID
    supervised_by = StringField()  # User ID
    
    # Compliance verification
    compliance_verified = BooleanField(default=False)
    compliance_verified_by = StringField()  # User ID
    compliance_verified_date = DateTimeField(null=True)
    
    # Additional metadata
    metadata = DictField(default=dict)
    
    meta = {
        'collection': 'enforcement_actions',
        'indexes': [
            'action_number',
            'violation_ticket_id',
            'facility_id',
            'organization_id',
            'action_type',
            'status',
            'action_date',
            'effective_date',
            'issued_by'
        ]
    }
    
    def __str__(self):
        return f"Action {self.action_number} - {self.action_type}"
    
    def activate_action(self):
        """Activate the enforcement action"""
        self.status = 'active'
        self.effective_date = datetime.utcnow()
        
        # Set deadlines based on action type
        if self.action_type == 'corrective_order':
            self.deadline_date = datetime.utcnow() + timedelta(days=30)
        elif self.action_type == 'fine':
            self.deadline_date = datetime.utcnow() + timedelta(days=30)
        
        self.save()
    
    def complete_action(self, completion_notes=""):
        """Complete the enforcement action"""
        self.status = 'completed'
        self.completion_date = datetime.utcnow()
        
        if completion_notes:
            if 'completion_notes' not in self.metadata:
                self.metadata['completion_notes'] = []
            self.metadata['completion_notes'].append({
                'timestamp': datetime.utcnow(),
                'notes': completion_notes
            })
        
        self.save()
    
    def verify_compliance(self, verifier_id, verification_notes=""):
        """Verify compliance with enforcement action"""
        self.compliance_verified = True
        self.compliance_verified_by = verifier_id
        self.compliance_verified_date = datetime.utcnow()
        
        if verification_notes:
            if 'verification_notes' not in self.metadata:
                self.metadata['verification_notes'] = []
            self.metadata['verification_notes'].append({
                'timestamp': datetime.utcnow(),
                'verifier_id': verifier_id,
                'notes': verification_notes
            })
        
        self.save()

class FineConfiguration(Document):
    """Fine configuration for dynamic penalty management"""
    
    id = StringField(primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Violation type (unique identifier)
    violation_type = StringField(
        required=True,
        unique=True,
        choices=[
            ('pm25_exceeded', 'PM2.5 Threshold Exceeded'),
            ('pm10_exceeded', 'PM10 Threshold Exceeded'),
            ('co_exceeded', 'CO Threshold Exceeded'),
            ('no2_exceeded', 'NO2 Threshold Exceeded'),
            ('voc_exceeded', 'VOC Threshold Exceeded'),
            ('license_expired', 'Environmental License Expired'),
            ('sensor_offline', 'Sensor Offline'),
            ('data_tampering', 'Data Tampering'),
            ('unauthorized_discharge', 'Unauthorized Discharge'),
            ('aqi_deviation', 'Sensor AQI Deviation Anomaly'),
            ('other', 'Other Violation')
        ]
    )
    
    # Base penalty amount
    base_penalty = FloatField(required=True, default=0.0)
    
    # Severity multipliers configuration
    severity_multipliers = DictField(
        default=lambda: {
            'minor': 1.0,
            'moderate': 1.5,
            'major': 2.0,
            'critical': 3.0
        }
    )
    
    # Configuration metadata
    is_active = BooleanField(default=True)
    currency = StringField(default='PKR')
    
    # Audit trail
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    updated_by = StringField()  # User ID who last updated
    
    # Additional notes
    description = StringField(max_length=500, default='')
    
    meta = {
        'collection': 'fine_configurations',
        'indexes': [
            'violation_type',
            'is_active',
            'created_at',
            'updated_at'
        ]
    }
    
    def __str__(self):
        return f"{self.violation_type} - {self.base_penalty} {self.currency}"
    
    def save(self, *args, **kwargs):
        """Override save to update updated_at timestamp"""
        self.updated_at = datetime.utcnow()
        super().save(*args, **kwargs)


class AQIBreakpointConfig(Document):
    """
    Configurable AQI breakpoint table for PM2.5 → AQI conversion.
    Stores the full breakpoint table as a single document so it can be
    edited by EPA Authority/Super Admin and applied system-wide.
    """

    id = StringField(primary_key=True, default='default')

    # Ordered list of breakpoint entries
    breakpoints = ListField(DictField(), default=list)

    # Status
    is_active = BooleanField(default=True)

    # Audit trail
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    updated_by = StringField()  # User ID

    meta = {
        'collection': 'aqi_breakpoint_configs',
        'indexes': [
            'is_active',
            'updated_at',
        ]
    }

    def __str__(self):
        return f"AQI Breakpoints ({len(self.breakpoints)} categories)"

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        super().save(*args, **kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'breakpoints': self.breakpoints,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class PEQSThresholdConfig(Document):
    """
    Configurable PEQS compliance thresholds for pollutant limits.
    Stores per-pollutant thresholds as a single document so EPA Authority
    and Super Admin can adjust the limits that trigger violations and fines.
    Applied system-wide across all sensors and organizations.
    """

    id = StringField(primary_key=True, default='default')

    # Pollutant thresholds with name, unit, limit, and identifier
    thresholds = ListField(DictField(), default=list)

    # Status
    is_active = BooleanField(default=True)

    # Audit trail
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    updated_by = StringField()  # User ID

    meta = {
        'collection': 'peqs_threshold_configs',
        'indexes': [
            'is_active',
            'updated_at',
        ]
    }

    def __str__(self):
        return f"PEQS Thresholds ({len(self.thresholds)} pollutants)"

    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        super().save(*args, **kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'thresholds': self.thresholds,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class EmailConfiguration(Document):
    """
    SMTP email configuration stored in the database.
    Auto-seeded on startup with fake values. Toggle email_enabled to activate.
    """
    
    id = StringField(primary_key=True, default='default')
    
    # Master toggle — must be ON for any emails to be sent
    email_enabled = BooleanField(default=False)
    
    # SMTP Server
    smtp_host = StringField(default='smtp.gmail.com')
    smtp_port = IntField(default=587)
    smtp_username = StringField(default='noreply@airtoxx.com')
    smtp_password = StringField(default='placeholder-secret')
    
    # Sender
    from_email = StringField(default='noreply@airtoxx.com')
    from_name = StringField(default='AirToxX System')
    
    # Status
    is_active = BooleanField(default=True)
    
    # Data settings
    readings_page_size = IntField(default=20)
    
    # IQAir API (3rd-party air quality data)
    iqair_api_key = StringField(default='')
    
    # Audit trail
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    updated_by = StringField()
    
    meta = {
        'collection': 'email_configurations',
        'indexes': [
            'is_active',
        ]
    }
    
    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        super().save(*args, **kwargs)
    
    def __str__(self):
        enabled = "ENABLED" if self.email_enabled else "DISABLED"
        return f"[{enabled}] SMTP {self.smtp_username} ({self.smtp_host}:{self.smtp_port})"
    
    def to_dict(self):
        """Serialize without exposing password"""
        return {
            'email_enabled': self.email_enabled,
            'smtp_host': self.smtp_host,
            'smtp_port': self.smtp_port,
            'smtp_username': self.smtp_username,
            'smtp_password': '********' if self.smtp_password else '',
            'from_email': self.from_email,
            'from_name': self.from_name,
            'is_active': self.is_active,
            'readings_page_size': self.readings_page_size,
            'iqair_api_key': self.iqair_api_key,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'updated_by': self.updated_by,
        }
