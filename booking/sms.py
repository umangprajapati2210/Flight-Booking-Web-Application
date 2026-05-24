from twilio.rest import Client
from django.conf import settings

def send_sms_notification(booking):
    """
    Sends dynamic SMS alerts (Confirmation, Cancellation, or Delay)
    to the traveler using Twilio based on the current booking status.
    """
    # 1. Validate Twilio configuration
    if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_PHONE_NUMBER]):
        print("SMS Error: Twilio credentials not found in settings.py")
        return False
    
    if not booking.contact_phone:
        print(f"SMS Error: No contact phone found for PNR {booking.pnr_number}")
        return False

    # 2. Initialize Twilio Client
    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    
    # 3. Prepare Dynamic Message Content
    status = booking.status
    first_pax = booking.passengers.first()
    name = first_pax.first_name if first_pax else "Traveler"
    arrival_city = booking.flight_details.get('arrival_airport', 'your destination')
    flight_no = booking.flight_details.get('flight_number', 'N/A')

    if status == 'CONFIRMED':
        message_body = (
            f"Hi {name}, your flight {flight_no} to {arrival_city} is CONFIRMED! "
            f"PNR: {booking.pnr_number}. Check your email for the e-ticket. "
            f"Safe Travels!"
        )
    elif status == 'CANCELLED':
        message_body = (
            f"ALERT: Hi {name}, your booking for flight {flight_no} to {arrival_city} "
            f"(PNR: {booking.pnr_number}) has been CANCELLED. Contact support for refund info."
        )
    elif status == 'DELAYED':
        message_body = (
            f"FLIGHT DELAY: Hi {name}, flight {flight_no} to {arrival_city} "
            f"(PNR: {booking.pnr_number}) is DELAYED. Please check the airport dashboard for updates."
        )
    else:
        # Do not send SMS for Pending or other intermediate statuses
        return False

    # 4. Send the SMS
    try:
        # Note: SMS has a 160 character limit for a single segment. 
        # These messages are designed to be concise.
        message = client.messages.create(
            body=message_body,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=booking.contact_phone
        )
        print(f"SMS Status [{status}] Sent Successfully! SID: {message.sid}")
        return True
    except Exception as e:
        print(f"Twilio API Error for PNR {booking.pnr_number}: {e}")
        return False