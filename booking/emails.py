import io
import json
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from .utils import generate_ticket_pdf

def send_booking_email(booking):
    """
    Sends dynamic notifications (Confirmation, Cancellation, or Delay) 
    to the traveler based on the booking status.
    """
    user = booking.user
    passengers = booking.passengers.all()
    first_pax = passengers.first()
    display_name = first_pax.first_name if first_pax else (user.first_name if user.first_name else "Traveler")
    
    # 1. Determine recipient email
    recipient_email = booking.contact_email if booking.contact_email else user.email
    if not recipient_email:
        print("Email Error: No recipient address found.")
        return False

    # 2. Dynamic Subject and Content based on Status
    status = booking.status
    airline = booking.flight_details.get('airline_name', 'Global Airways')
    flight_no = booking.flight_details.get('flight_number', 'N/A')
    route = f"{booking.flight_details.get('departure_airport')} to {booking.flight_details.get('arrival_airport')}"

    if status == 'CONFIRMED':
        subject = f"TICKET CONFIRMED: {route} (PNR: {booking.pnr_number})"
        message_body = f"""
        Hello {display_name},
        
        Great news! Your flight booking with {airline} is now officially CONFIRMED.
        
        PNR: {booking.pnr_number}
        Flight: {flight_no}
        Route: {route}
        
        Your e-ticket is attached to this email. Please present it at the check-in counter.
        """
    elif status == 'CANCELLED':
        subject = f"BOOKING CANCELLED: PNR {booking.pnr_number}"
        message_body = f"""
        Hello {display_name},
        
        This is to notify you that your booking for flight {flight_no} ({route}) has been CANCELLED.
        
        If this was not requested by you, please contact our support team immediately. 
        Any eligible refunds will be processed back to your original payment method.
        """
    elif status == 'DELAYED':
        subject = f"FLIGHT DELAY ALERT: {flight_no} (PNR: {booking.pnr_number})"
        message_body = f"""
        Hello {display_name},
        
        We would like to inform you that your flight {flight_no} from {route} has been DELAYED.
        
        Please check the live flight status on our dashboard or at the airport for the updated departure time. 
        We apologize for the inconvenience.
        """
    else:
        # Default for other statuses like PENDING
        return False

    # 3. Create Email Object
    email = EmailMessage(
        subject,
        message_body,
        settings.EMAIL_HOST_USER,
        [recipient_email.strip()],
    )

    # 4. Attach PDF only for CONFIRMED bookings
    if status == 'CONFIRMED':
        pdf_content = generate_ticket_pdf(booking, passengers)
        if pdf_content:
            email.attach(f"Ticket_{booking.pnr_number}.pdf", pdf_content, 'application/pdf')

    # 5. Send
    try:
        email.send(fail_silently=False)
        return True
    except Exception as e:
        print(f"SMTP Error for {booking.pnr_number}: {e}")
        return False