"""
Email notification utilities for violation and appeal updates.
Uses Google SMTP to send emails to organization email addresses.
"""
import smtplib
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.conf import settings
from accounts.models import Organization

logger = logging.getLogger(__name__)


def get_organization_email(organization_id):
    """Get the organization's email address from their ID"""
    try:
        org = Organization.objects.get(id=organization_id)
        if org.email:
            return org.email
        logger.warning(f"Organization {organization_id} has no email configured")
    except Organization.DoesNotExist:
        logger.warning(f"Organization {organization_id} not found")
    return None


def send_email(to_email, subject, html_body):
    """Send an HTML email using SMTP from database config (or env fallback).
    Returns (success: bool, error_message: str or None).
    """
    if not to_email:
        logger.warning("No recipient email — skipping notification")
        return (False, 'No recipient email')

    # Try database-stored SMTP config first
    from .models import EmailConfiguration
    smtp_host = None
    smtp_port = None
    smtp_user = None
    smtp_pass = None
    from_email = None

    try:
        db_config = EmailConfiguration.objects.filter(is_active=True).first()
        if db_config:
            # Check master toggle — if disabled, skip silently
            if not db_config.email_enabled:
                logger.info("Email notifications disabled in config — skipping")
                return (False, 'Email notifications are disabled in Settings')
            smtp_host = db_config.smtp_host
            smtp_port = db_config.smtp_port
            smtp_user = db_config.smtp_username
            smtp_pass = db_config.smtp_password
            from_email = db_config.from_email
    except Exception:
        pass

    # Fall back to environment variables if no DB config
    if not smtp_host:
        smtp_host = settings.GOOGLE_SMTP_HOST
        smtp_port = settings.GOOGLE_SMTP_PORT
        smtp_user = settings.GOOGLE_SMTP_USER
        smtp_pass = settings.GOOGLE_SMTP_PASSWORD
        from_email = settings.FROM_EMAIL

    if not all([smtp_host, smtp_user, smtp_pass]):
        logger.warning("SMTP not fully configured — skipping email notification")
        return (False, 'SMTP not configured — set up credentials in Settings')

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = from_email
        msg['To'] = to_email
        msg.attach(MIMEText(html_body, 'html'))

        smtp_port = int(smtp_port) if smtp_port else 587
        
        # Use SSL for port 465, STARTTLS for 587
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)

        logger.info(f"Email sent to {to_email}: {subject}")
        return (True, None)
    except smtplib.SMTPAuthenticationError:
        logger.error(f"SMTP authentication failed for {smtp_user} — check credentials")
        return (False, 'SMTP authentication failed — check credentials in Settings')
    except (smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError, OSError) as e:
        err_msg = str(e)
        logger.error(f"SMTP connection error to {smtp_host}:{smtp_port}: {err_msg}")
        if 'gmail.com' in smtp_host.lower():
            hint = 'For Gmail, use an App Password (enable 2FA → generate App Password in Google Account settings). Regular passwords are blocked.'
            return (False, f'Gmail connection failed — {hint}')
        return (False, f'SMTP connection error: {err_msg}')
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending to {to_email}: {str(e)}")
        return (False, f'SMTP error: {str(e)}')
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return (False, str(e))


def send_violation_notification(organization_id, ticket):
    """
    Send a violation notification email to the organization.
    Called when a new violation ticket is created (auto or manual).
    Updates the ticket with email_sent_at on success.
    """
    org_email = get_organization_email(organization_id)
    if not org_email:
        return _update_ticket_email_status(ticket, False, 'No organization email configured')

    violation_type_display = ticket.violation_type.replace('_', ' ').title()
    severity_display = ticket.severity_level.title() if ticket.severity_level else 'N/A'
    penalty = f"PKR {ticket.penalty_amount:,.0f}" if ticket.penalty_amount else 'TBD'
    
    subject = f"⚠️ Environmental Violation - {ticket.ticket_number}"

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background: #f4f4f5; padding: 20px; margin: 0;">
        <div style="max-width: 600px; margin: auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,0.08);">
            <div style="background: #dc2626; padding: 24px 32px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px;">🚨 Environmental Violation</h1>
            </div>
            <div style="padding: 32px;">
                <p style="color: #374151; font-size: 15px; line-height: 1.6;">
                    A new environmental violation has been recorded for your facility in the AirToxX system.
                </p>
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600; width: 40%;">Ticket Number</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px; font-weight: 700;">{ticket.ticket_number}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Violation Type</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px;">{violation_type_display}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Severity</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px;">{severity_display}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Penalty Amount</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #dc2626; font-size: 14px; font-weight: 700;">{penalty}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Facility</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px;">{ticket.facility_name}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; color: #6b7280; font-size: 13px; font-weight: 600;">Status</td>
                        <td style="padding: 10px 14px; color: #111827; font-size: 14px;">{ticket.status.title()}</td>
                    </tr>
                </table>
                <div style="background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 16px; margin: 20px 0;">
                    <p style="color: #991b1b; font-size: 13px; margin: 0; line-height: 1.5;">
                        <strong>Action Required:</strong> Please log in to the AirToxX system to review this violation. 
                        Payment may be required within {ticket.payment_due_date.strftime('%d %B %Y') if hasattr(ticket, 'payment_due_date') and ticket.payment_due_date else '30 days'}.
                    </p>
                </div>
                <p style="color: #9ca3af; font-size: 12px; text-align: center; margin-top: 32px;">
                    AirToxX — Environmental Monitoring & Compliance System
                </p>
            </div>
        </div>
    </body>
    </html>
    """

    return _update_ticket_email_status(ticket, send_email(org_email, subject, html_body))


def _update_ticket_email_status(ticket, result):
    """Update the violation ticket with email sent status.
    result is a tuple (success: bool, error_message: str or None) from send_email().
    """
    try:
        success, err_msg = result if isinstance(result, tuple) else (result, None)
        if success:
            ticket.email_sent_at = datetime.utcnow()
            ticket.email_error = None
        else:
            if not ticket.email_sent_at:
                ticket.email_error = err_msg or 'Email not sent — check SMTP configuration or enable email notifications in Settings'
        ticket.save()
    except Exception as e:
        logger.warning(f"Failed to update email status on ticket: {e}")
    return success


def _update_appeal_email_status(appeal, result, action, error_msg=None):
    """Log email notification status in the appeal's communication_log.
    result is a tuple (success: bool, error_message: str or None) from send_email(),
    or a plain bool for direct calls.
    """
    try:
        if isinstance(result, tuple):
            success, err_msg = result
            error_msg = error_msg or err_msg
        else:
            success = result
        status_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'email_notification',
            'action': action,
            'success': success,
            'message': f"Appeal {action} email {'sent' if success else 'failed'}: {error_msg or ''}"
        }
        if not hasattr(appeal, 'communication_log') or not appeal.communication_log:
            appeal.communication_log = []
        appeal.communication_log.append(status_entry)
        appeal.save()
    except Exception as e:
        logger.warning(f"Failed to log email status on appeal: {e}")
    return success

def send_appeal_notification(organization_id, appeal, violation, action):
    """
    Send an appeal decision notification email to the organization.
    
    Args:
        organization_id: The organization's MongoDB ID
        appeal: AppealProcess document
        violation: ViolationTicket document
        action: 'approved' or 'denied'
    """
    org_email = get_organization_email(organization_id)
    if not org_email:
        return _update_appeal_email_status(appeal, False, action, 'No organization email configured')

    action_label = "Approved ✅" if action == 'approved' else "Denied ❌"
    header_color = "#059669" if action == 'approved' else "#dc2626"
    appeal_status_display = appeal.status.replace('_', ' ').title() if appeal.status else 'N/A'
    subject = f"📋 Appeal {action.title()} - {appeal.appeal_number}"

    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background: #f4f4f5; padding: 20px; margin: 0;">
        <div style="max-width: 600px; margin: auto; background: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,0.08);">
            <div style="background: {header_color}; padding: 24px 32px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 24px;">📋 Appeal Decision</h1>
            </div>
            <div style="padding: 32px;">
                <p style="color: #374151; font-size: 15px; line-height: 1.6;">
                    An appeal for violation <strong>{violation.ticket_number}</strong> has been reviewed and a decision has been made.
                </p>
                <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600; width: 40%;">Appeal Number</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px; font-weight: 700;">{appeal.appeal_number}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Appeal Status</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px;">{appeal_status_display}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Violation Ticket</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px;">{violation.ticket_number}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #6b7280; font-size: 13px; font-weight: 600;">Decision</td>
                        <td style="padding: 10px 14px; border-bottom: 1px solid #e5e7eb; color: #111827; font-size: 14px; font-weight: 700;">{action_label}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 14px; color: #6b7280; font-size: 13px; font-weight: 600;">Decision Reason</td>
                        <td style="padding: 10px 14px; color: #111827; font-size: 14px;">{appeal.decision_reason or 'N/A'}</td>
                    </tr>
                </table>
                <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 16px; margin: 20px 0;">
                    <p style="color: #166534; font-size: 13px; margin: 0; line-height: 1.5;">
                        <strong>Next Steps:</strong> Please log in to the AirToxX system to view the full details of this decision.
                    </p>
                </div>
                <p style="color: #9ca3af; font-size: 12px; text-align: center; margin-top: 32px;">
                    AirToxX — Environmental Monitoring & Compliance System
                </p>
            </div>
        </div>
    </body>
    </html>
    """

    return _update_appeal_email_status(appeal, send_email(org_email, subject, html_body), action)
