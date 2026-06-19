from rest_framework import serializers
from datetime import datetime, timedelta
import uuid
from .models import ViolationTicket, AppealProcess, EnforcementAction
from accounts.models import User
from facilities.models import IndustrialFacility


class ViolationTicketSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    ticket_number = serializers.CharField(read_only=True)
    facility_id = serializers.UUIDField()
    violation_type = serializers.ChoiceField(choices=[
        ('pm25_exceeded', 'PM2.5 Exceeded'),
        ('pm10_exceeded', 'PM10 Exceeded'),
        ('co_exceeded', 'CO Exceeded'),
        ('no2_exceeded', 'NO2 Exceeded'),
        ('voc_exceeded', 'VOC Exceeded'),
        ('license_expired', 'License Expired'),
        ('sensor_offline', 'Sensor Offline'),
        ('data_tampering', 'Data Tampering'),
        ('unauthorized_discharge', 'Unauthorized Discharge'),
        ('other', 'Other')
    ])
    severity_level = serializers.ChoiceField(choices=[
        ('minor', 'Minor'),
        ('moderate', 'Moderate'),
        ('major', 'Major'),
        ('critical', 'Critical')
    ])
    description = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    evidence_photos = serializers.ListField(child=serializers.CharField(max_length=500), required=False)
    evidence_videos = serializers.ListField(child=serializers.CharField(max_length=500), required=False)
    evidence_documents = serializers.ListField(child=serializers.CharField(max_length=500), required=False)
    base_penalty = serializers.IntegerField(read_only=True)
    calculated_penalty = serializers.FloatField(read_only=True)
    penalty_amount = serializers.IntegerField(read_only=True)
    payment_due_date = serializers.DateTimeField(read_only=True)
    duration_multiplier = serializers.FloatField(default=1.0)
    repeat_offense_multiplier = serializers.FloatField(default=1.0)
    status = serializers.ChoiceField(choices=[
        ('open', 'Open'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('appealed', 'Appealed'),
        ('closed', 'Closed')
    ], default='open')
    payment_status = serializers.ChoiceField(
        choices=[
            ('pending', 'Pending'),
            ('paid', 'Paid'),
            ('overdue', 'Overdue')
        ],
        read_only=True
    )
    payment_date = serializers.DateTimeField(read_only=True)
    payment_reference = serializers.CharField(read_only=True)
    issued_by_id = serializers.UUIDField(read_only=True)
    issued_at = serializers.DateTimeField(read_only=True)
    facility_name = serializers.SerializerMethodField()
    issued_by_name = serializers.SerializerMethodField()
    
    def get_facility_name(self, obj):
        try:
            facility = IndustrialFacility.objects.get(id=obj.facility_id)
            return facility.name
        except:
            return "Unknown Facility"
    
    def get_issued_by_name(self, obj):
        try:
            user = User.objects.get(id=obj.issued_by_id)
            return f"{user.first_name} {user.last_name}"
        except:
            return "Unknown User"
    
    def create(self, validated_data):
        user = self.context['request'].user
        
        # Remove fields that don't exist on the model
        validated_data.pop('description', None)
        validated_data.pop('evidence_photos', None)
        validated_data.pop('evidence_videos', None)
        validated_data.pop('evidence_documents', None)
        validated_data.pop('issued_by_id', None)
        
        # Convert facility_id to string (MongoDB requires string IDs)
        if 'facility_id' in validated_data:
            validated_data['facility_id'] = str(validated_data['facility_id'])
        
        # Add model-specific fields
        validated_data['violation_date'] = datetime.utcnow()
        validated_data['status'] = 'open'
        
        # Generate ticket number
        ticket_count = ViolationTicket.objects.count() + 1
        validated_data['ticket_number'] = f"VIO-{datetime.utcnow().strftime('%Y%m%d')}-{ticket_count:04d}"
        
        # Get facility details - this is required
        try:
            facility = IndustrialFacility.objects.get(id=validated_data['facility_id'])
            validated_data['facility_name'] = facility.name
            validated_data['organization_id'] = str(facility.organization_id)
        except IndustrialFacility.DoesNotExist:
            raise serializers.ValidationError({'facility_id': 'Facility not found'})
        except Exception as e:
            raise serializers.ValidationError({'facility_id': f'Error fetching facility: {str(e)}'})
        
        ticket = ViolationTicket(**validated_data)
        
        # Calculate penalty if method exists
        if hasattr(ticket, 'calculate_penalty'):
            ticket.calculate_penalty()
        
        ticket.save()
        return ticket
    
    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            setattr(instance, key, value)
        
        if 'violation_type' in validated_data or 'severity_level' in validated_data:
            instance.calculate_penalty()
        
        instance.updated_at = datetime.utcnow()
        instance.save()
        return instance


class AppealProcessSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    appeal_number = serializers.CharField(read_only=True)
    violation_ticket_id = serializers.UUIDField()
    ticket_number = serializers.CharField(read_only=True)
    appellant_id = serializers.UUIDField()
    appellant_name = serializers.CharField(read_only=True)
    appellant_role = serializers.CharField(read_only=True)
    appellant_organization = serializers.CharField(read_only=True)
    appeal_reason = serializers.CharField(max_length=1000)
    appeal_description = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    requested_action = serializers.ChoiceField(
        choices=[
            ('dismiss_ticket', 'Dismiss Ticket Completely'),
            ('reduce_penalty', 'Reduce Penalty Amount'),
            ('extend_payment_deadline', 'Extend Payment Deadline'),
            ('modify_corrective_actions', 'Modify Corrective Actions'),
            ('other', 'Other')
        ],
        required=False
    )
    status = serializers.ChoiceField(choices=[
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('additional_info_requested', 'Additional Info Requested'),
        ('hearing_scheduled', 'Hearing Scheduled'),
        ('in_deliberation', 'In Deliberation'),
        ('decision_made', 'Decision Made'),
        ('closed', 'Closed'),
        ('withdrawn', 'Withdrawn')
    ], default='submitted')
    assigned_reviewer_id = serializers.UUIDField(required=False)
    assigned_reviewer_name = serializers.CharField(read_only=True)
    decision = serializers.ChoiceField(
        choices=[
            ('appeal_granted', 'Appeal Granted'),
            ('appeal_partially_granted', 'Appeal Partially Granted'),
            ('appeal_denied', 'Appeal Denied'),
            ('appeal_dismissed', 'Appeal Dismissed'),
            ('remanded_for_reconsideration', 'Remanded for Reconsideration')
        ],
        required=False
    )
    decision_reason = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    original_penalty = serializers.FloatField(required=False)
    revised_penalty = serializers.FloatField(required=False)
    submitted_at = serializers.DateTimeField(read_only=True)
    reviewed_at = serializers.DateTimeField(required=False)
    decided_at = serializers.DateTimeField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True, source='submitted_at')
    updated_at = serializers.DateTimeField(read_only=True, source='reviewed_at')
    violation_details = serializers.SerializerMethodField()
    reviewer_name = serializers.SerializerMethodField()
    
    def get_violation_details(self, obj):
        try:
            violation = ViolationTicket.objects.get(id=obj.violation_ticket_id)
            return {
                'violation_type': violation.violation_type,
                'severity_level': violation.severity_level,
                'penalty_amount': violation.penalty_amount,
                'status': violation.status
            }
        except:
            return None
    
    def get_reviewer_name(self, obj):
        if hasattr(obj, 'assigned_reviewer_id') and obj.assigned_reviewer_id:
            try:
                user = User.objects.get(id=obj.assigned_reviewer_id)
                return f"{user.first_name} {user.last_name}"
            except:
                return "Unknown User"
        return None
    
    def create(self, validated_data):
        # Map serializer fields to model fields
        appeal_data = {
            'appeal_number': f"APL-{datetime.utcnow().strftime('%Y')}-{str(uuid.uuid4())[:8].upper()}",
            'violation_ticket_id': str(validated_data.get('violation_ticket_id')),
            'appellant_id': str(validated_data.get('appellant_id')),
            'appeal_reason': validated_data.get('appeal_reason'),
            'appeal_description': validated_data.get('appeal_description', ''),
            'requested_action': validated_data.get('requested_action', 'dismiss_ticket'),
            'status': validated_data.get('status', 'submitted'),
            'original_penalty': validated_data.get('original_penalty', 0),
            'submitted_at': datetime.utcnow(),
        }
        
        # Get ticket number from violation
        try:
            violation = ViolationTicket.objects.get(id=appeal_data['violation_ticket_id'])
            appeal_data['ticket_number'] = violation.ticket_number
            if not appeal_data.get('original_penalty'):
                appeal_data['original_penalty'] = violation.penalty_amount
        except:
            appeal_data['ticket_number'] = 'UNKNOWN'
        
        # Add reviewer if provided
        if 'assigned_reviewer_id' in validated_data:
            appeal_data['assigned_reviewer_id'] = str(validated_data['assigned_reviewer_id'])
            try:
                reviewer = User.objects.get(id=appeal_data['assigned_reviewer_id'])
                appeal_data['assigned_reviewer_name'] = f"{reviewer.first_name} {reviewer.last_name}"
            except:
                pass
        
        # Get appellant info
        try:
            appellant = User.objects.get(id=appeal_data['appellant_id'])
            appeal_data['appellant_name'] = f"{appellant.first_name} {appellant.last_name}"
            appeal_data['appellant_role'] = appellant.role
            appeal_data['appellant_organization'] = appellant.organization_name
        except:
            appeal_data['appellant_name'] = 'Unknown'
            appeal_data['appellant_role'] = 'unknown'
            appeal_data['appellant_organization'] = 'Unknown'
        
        appeal = AppealProcess(**appeal_data)
        appeal.save()
        
        # Update violation ticket status
        try:
            violation.status = 'appealed'
            violation.save()
        except:
            pass
        
        return appeal
    
    def update(self, instance, validated_data):
        # Map serializer fields to model fields
        for key, value in validated_data.items():
            if key == 'assigned_reviewer_id':
                setattr(instance, 'assigned_reviewer_id', str(value))
                try:
                    reviewer = User.objects.get(id=str(value))
                    instance.assigned_reviewer_name = f"{reviewer.first_name} {reviewer.last_name}"
                except:
                    pass
            elif key in ['status', 'decision', 'decision_reason', 'revised_penalty', 'reviewed_at']:
                setattr(instance, key, value)
            else:
                setattr(instance, key, value)
        
        instance.reviewed_at = datetime.utcnow()
        instance.save()
        return instance


class EnforcementActionSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    violation_ticket_id = serializers.UUIDField()
    action_type = serializers.ChoiceField(choices=[
        ('warning', 'Warning'),
        ('fine', 'Fine'),
        ('suspension', 'Suspension'),
        ('revocation', 'Revocation'),
        ('shutdown', 'Shutdown'),
        ('seizure', 'Seizure'),
        ('injunction', 'Injunction')
    ])
    action_description = serializers.CharField(max_length=1000)
    fine_amount = serializers.IntegerField(required=False)
    suspension_duration = serializers.IntegerField(required=False)
    effective_date = serializers.DateTimeField()
    expiry_date = serializers.DateTimeField(required=False)
    executed_by_id = serializers.UUIDField(read_only=True)
    action_date = serializers.DateTimeField(read_only=True)
    compliance_verified = serializers.BooleanField(default=False)
    compliance_verified_by_id = serializers.UUIDField(required=False)
    compliance_verified_at = serializers.DateTimeField(required=False)
    compliance_notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=[
        ('pending', 'Pending'),
        ('executed', 'Executed'),
        ('compliance_verified', 'Compliance Verified'),
        ('expired', 'Expired'),
        ('revoked', 'Revoked')
    ], default='pending')
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    violation_details = serializers.SerializerMethodField()
    executed_by_name = serializers.SerializerMethodField()
    
    def get_violation_details(self, obj):
        try:
            violation = ViolationTicket.objects.get(id=obj.violation_ticket_id)
            return {
                'violation_type': violation.violation_type,
                'severity_level': violation.severity_level,
                'facility_id': violation.facility_id,
                'penalty_amount': violation.penalty_amount
            }
        except:
            return None
    
    def get_executed_by_name(self, obj):
        try:
            user = User.objects.get(id=obj.executed_by_id)
            return f"{user.first_name} {user.last_name}"
        except:
            return "Unknown User"
    
    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['executed_by_id'] = user.id
        validated_data['action_date'] = datetime.utcnow()
        validated_data['created_at'] = datetime.utcnow()
        validated_data['updated_at'] = datetime.utcnow()
        
        action = EnforcementAction(**validated_data)
        action.save()
        
        # Update violation ticket status
        try:
            violation = ViolationTicket.objects.get(id=validated_data['violation_ticket_id'])
            violation.status = 'resolved'
            violation.save()
        except:
            pass
        
        return action
    
    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            setattr(instance, key, value)
        
        instance.updated_at = datetime.utcnow()
        instance.save()
        return instance


class ViolationStatisticsSerializer(serializers.Serializer):
    total_violations = serializers.IntegerField()
    open_violations = serializers.IntegerField()
    resolved_violations = serializers.IntegerField()
    appealed_violations = serializers.IntegerField()
    violations_by_type = serializers.DictField()
    violations_by_severity = serializers.DictField()
    total_penalties = serializers.FloatField()
    paid_penalties = serializers.FloatField()
    pending_penalties = serializers.FloatField()
    top_violating_facilities = serializers.ListField()
    monthly_trends = serializers.ListField()


class EnforcementSummarySerializer(serializers.Serializer):
    total_actions = serializers.IntegerField()
    actions_by_type = serializers.DictField()
    total_fines = serializers.FloatField()
    total_suspensions = serializers.IntegerField()
    total_shutdowns = serializers.IntegerField()
    compliance_rate = serializers.FloatField()
    average_resolution_time = serializers.FloatField()
    monthly_enforcement_trends = serializers.ListField()