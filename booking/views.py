import json
import uuid
import requests
from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.conf import settings
from django.utils import timezone
from django.db.models import Sum

from .models import Booking, Passenger, Airport
from .utils import generate_ticket_pdf
from .emails import send_booking_email

def to_ist(iso_str):
    """
    Converts GMT ISO strings from Amadeus API to IST (GMT +5:30).
    """
    if not iso_str: return ""
    try:
        clean_iso = iso_str.split('+')[0].replace('Z', '')
        dt = datetime.fromisoformat(clean_iso)
        ist_dt = dt + timedelta(hours=5, minutes=30)
        return ist_dt.isoformat()
    except (ValueError, TypeError): return iso_str

def get_amadeus_token():
    """
    Retrieves the OAuth2 bearer token for the Amadeus Test API.
    """
    auth_url = "https://test.api.amadeus.com/v1/security/oauth2/token"
    auth_data = {
        'grant_type': 'client_credentials',
        'client_id': settings.AMADEUS_API_KEY,
        'client_secret': settings.AMADEUS_API_SECRET
    }
    try:
        res = requests.post(auth_url, data=auth_data, timeout=5)
        return res.json().get('access_token') if res.status_code == 200 else None
    except: return None

def home_view(request):
    """
    Processes the flight search form from the Canvas.
    Includes self-healing logic to auto-populate airports if the database is empty.
    """
    # AUTO-SEED LOGIC: If database is empty, fill it with major hubs automatically
    if not Airport.objects.exists():
        major_hubs = [
            {'code': 'DEL', 'name': 'Indira Gandhi International', 'city': 'New Delhi'},
            {'code': 'BOM', 'name': 'Chhatrapati Shivaji International', 'city': 'Mumbai'},
            {'code': 'AMD', 'name': 'Sardar Vallabhbhai Patel International', 'city': 'Ahmedabad'},
            {'code': 'BLR', 'name': 'Kempegowda International', 'city': 'Bengaluru'},
            {'code': 'MAA', 'name': 'Chennai International', 'city': 'Chennai'},
            {'code': 'CCU', 'name': 'Netaji Subhash Chandra Bose', 'city': 'Kolkata'},
            {'code': 'HYD', 'name': 'Rajiv Gandhi International', 'city': 'Hyderabad'},
            {'code': 'DXB', 'name': 'Dubai International', 'city': 'Dubai'},
            {'code': 'SIN', 'name': 'Changi Airport', 'city': 'Singapore'},
            {'code': 'LHR', 'name': 'London Heathrow', 'city': 'London'},
        ]
        for hub in major_hubs:
            Airport.objects.get_or_create(code=hub['code'], defaults={'name': hub['name'], 'city': hub['city'], 'country': 'India'})

    if request.method == 'POST':
        dep_code = request.POST.get('departure_airport')
        arr_code = request.POST.get('arrival_airport')
        f_date = request.POST.get('flight_date')
        ret_date = request.POST.get('return_date')
        trip_type = request.POST.get('trip_type', 'one_way')
        cabin = request.POST.get('cabin_class', 'ECONOMY')

        if dep_code == arr_code:
            messages.error(request, "Origin and Destination cannot be the same.")
            return redirect('home')

        # Store search data in session for persistence across pages
        request.session['adult_count'] = int(request.POST.get('adults', 1))
        request.session['total_passengers'] = int(request.session['adult_count'])
        request.session['trip_type'] = trip_type
        request.session['return_date'] = ret_date
        request.session['selected_cabin'] = cabin
        
        return redirect('search_results', 
                        departure_code=dep_code, 
                        arrival_code=arr_code, 
                        flight_date=f_date)

    # Fetch airports to populate the dropdowns in home.html
    airports = Airport.objects.all().order_by('city')
    return render(request, 'booking/home.html', {
        'airports': airports, 
        'today': timezone.now()
    })

def search_results_view(request, departure_code, arrival_code, flight_date):
    """
    Fetches live flight offers. Includes pricing logic for different cabin classes.
    """
    total_pax = int(request.session.get('total_passengers', 1))
    cabin = request.session.get('selected_cabin', 'ECONOMY')
    trip_type = request.session.get('trip_type', 'one_way')
    
    # Safe fallback for return_date to prevent NoReverseMatch in templates
    return_date = request.session.get('return_date')
    if not return_date and trip_type == 'round_trip':
        try:
            dep_dt = datetime.strptime(flight_date, '%Y-%m-%d')
            return_date = (dep_dt + timedelta(days=3)).strftime('%Y-%m-%d')
        except: return_date = flight_date

    now_ist = (timezone.now() + timedelta(hours=5, minutes=30)).replace(tzinfo=None)
    
    # Cache key includes cabin to ensure correct pricing distinction
    raw_session_key = f"raw_api_results_{departure_code}_{arrival_code}_{flight_date}_{cabin}"
    all_flights = request.session.get(raw_session_key, [])

    if not all_flights:
        token = get_amadeus_token()
        if token:
            try:
                url = "https://test.api.amadeus.com/v2/shopping/flight-offers"
                params = {
                    'originLocationCode': departure_code, 
                    'destinationLocationCode': arrival_code, 
                    'departureDate': flight_date, 
                    'adults': total_pax,
                    'travelClass': cabin, 
                    'currencyCode': 'INR',
                    'max': 15 # Fetch more results to avoid "only one flight" issue
                }
                res = requests.get(url, params=params, headers={'Authorization': f'Bearer {token}'}, timeout=15)
                if res.status_code == 200:
                    data = res.json().get('data', [])
                    carriers = res.json().get('dictionaries', {}).get('carriers', {})
                    
                    # Simulated Multipliers for professional pricing variety in Test Environment
                    multiplier = 1.8 if cabin == 'PREMIUM_ECONOMY' else 3.5 if cabin == 'BUSINESS' else 1.0
                    
                    for item in data:
                        itinerary = item['itineraries'][0]
                        seg = itinerary['segments'][0]
                        base_price = float(item['price']['total'])
                        
                        all_flights.append({
                            'id': f"API-{item['id']}",
                            'airline_name': carriers.get(seg['carrierCode'], seg['carrierCode']),
                            'airline_code': seg['carrierCode'],
                            'flight_number': f"{seg['carrierCode']}-{seg['number']}",
                            'departure_airport': departure_code, 
                            'arrival_airport': arrival_code,
                            'departure_time': to_ist(seg['departure']['at']),
                            'arrival_time': to_ist(seg['arrival']['at']),
                            'price': round(base_price * multiplier, 2),
                            'duration': itinerary['duration'].replace('PT', '').lower()
                        })
                    request.session[raw_session_key] = all_flights
            except: pass

    # Sort results
    active_sort = request.GET.get('sort', 'time')
    if active_sort == 'price': flights = sorted(all_flights, key=lambda x: x['price'])
    else: flights = sorted(all_flights, key=lambda x: x['departure_time'])

    return render(request, 'booking/search_results.html', {
        'flights': flights, 'departure_code': departure_code, 'arrival_code': arrival_code,
        'flight_date': flight_date, 'trip_type': trip_type, 
        'cabin_display': cabin.replace('_', ' ').title(), 
        'active_sort': active_sort, 'total_pax': total_pax,
        'return_date': return_date, 'is_selecting_return': request.GET.get('outbound_id') is not None
    })

@login_required
def book_flight_view(request, flight_id):
    """
    Handles traveler detail entry and links booking to the logged-in user.
    """
    out_id = request.GET.get('outbound_id')
    adult_count = int(request.session.get('adult_count', 1))
    
    outbound_details, inbound_details = None, None
    for key in list(request.session.keys()):
        if "results_" in key:
            for f in request.session[key]:
                if f['id'] == (out_id or flight_id): outbound_details = f
                if out_id and f['id'] == flight_id: inbound_details = f

    if not outbound_details: return redirect('home')

    if request.method == 'POST':
        cost = float(outbound_details['price']) + (float(inbound_details['price']) if inbound_details else 0)
        booking = Booking.objects.create(
            user=request.user, pnr_number=uuid.uuid4().hex[:6].upper(),
            total_cost=cost, flight_details={'outbound': outbound_details, 'inbound': inbound_details},
            status='PENDING', cabin_class=request.session.get('selected_cabin', 'ECONOMY'),
            contact_email=request.POST.get('contact_email'), contact_phone=request.POST.get('phone_number')
        )
        
        f_names = request.POST.getlist('first_name[]')
        l_names = request.POST.getlist('last_name[]')
        ages = request.POST.getlist('age[]')
        
        for i in range(len(f_names)):
            Passenger.objects.create(booking=booking, first_name=f_names[i], last_name=l_names[i], age=int(ages[i] or 25))
        
        return redirect('payment_gateway', booking_id=booking.id)

    return render(request, 'booking/book_flight.html', {
        'adult_range': range(adult_count), 
        'total_pax': adult_count, 
        'flight_details': outbound_details, 
        'inbound_details': inbound_details
    })

@login_required
def payment_gateway_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        booking.payment_id = f"PAY-{uuid.uuid4().hex[:8].upper()}"
        booking.status = 'WAITING_FOR_APPROVAL'
        booking.save()
        send_booking_email(booking)
        return redirect('booking_confirmation', booking_id=booking.id)
    return render(request, 'booking/payment.html', {'booking': booking})

@login_required
def booking_confirmation_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'booking/booking_confirmation.html', {
        'booking': booking, 
        'passengers': booking.passengers.all(),
        'has_return': bool(booking.flight_details.get('inbound'))
    })

@login_required
def my_bookings_view(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-booking_date')
    total_spent = bookings.filter(status__in=['CONFIRMED', 'WAITING_FOR_APPROVAL']).aggregate(Sum('total_cost'))['total_cost__sum'] or 0
    return render(request, 'booking/my_bookings.html', {'bookings': bookings, 'total_spent': total_spent})

@login_required
def cancel_booking_view(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.status in ['WAITING_FOR_APPROVAL', 'CONFIRMED']:
        booking.status = 'CANCELLATION_REQUESTED'
        booking.save()
    return redirect('my_bookings')

@login_required
def boarding_pass_view(request, passenger_id):
    """
    Renders the digital boarding pass for a specific passenger.
    Fixes the NoReverseMatch/AttributeError in urls.py.
    """
    passenger = get_object_or_404(Passenger, id=passenger_id, booking__user=request.user)
    leg = request.GET.get('leg', 'outbound')
    fd = passenger.booking.flight_details.get(leg)
    
    if not fd:
        return redirect('my_bookings')
        
    return render(request, 'booking/boarding_pass.html', {
        'passenger': passenger,
        'booking': passenger.booking,
        'fd': fd,
        'leg_name': leg.replace('_', ' ').title(),
        'boarding_time': "45 mins before departure",
        'qr_data': f"PNR:{passenger.booking.pnr_number}|LEG:{leg}"
    })

@login_required
def download_ticket_pdf(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    leg = request.GET.get('leg', 'outbound')
    if booking.status != 'CONFIRMED':
        return HttpResponse("Ticket not yet issued. Pending approval.", status=403)
    pdf = generate_ticket_pdf(booking, booking.passengers.all(), leg=leg)
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Ticket_{booking.pnr_number}.pdf"'
    return response

# --- ADMINISTRATIVE DASHBOARD VIEWS ---

@login_required
def admin_request_dashboard(request):
    if not request.user.is_staff: return redirect('home')
    approvals = Booking.objects.filter(status='WAITING_FOR_APPROVAL').order_by('booking_date')
    refunds = Booking.objects.filter(status='CANCELLATION_REQUESTED').order_by('booking_date')
    return render(request, 'booking/admin_manage.html', {'approvals': approvals, 'refunds': refunds})

@login_required
def admin_approve_booking(request, booking_id):
    if not request.user.is_staff: return redirect('home')
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status == 'WAITING_FOR_APPROVAL':
        booking.status = 'CONFIRMED'
        booking.save()
        send_booking_email(booking)
    return redirect('admin_request_dashboard')

@login_required
def admin_confirm_refund(request, booking_id):
    if not request.user.is_staff: return redirect('home')
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.status == 'CANCELLATION_REQUESTED':
        booking.status = 'CANCELLED'
        booking.save()
        send_booking_email(booking)
    return redirect('admin_request_dashboard')

@login_required
def admin_mark_delayed(request, booking_id):
    if not request.user.is_staff: return redirect('home')
    booking = get_object_or_404(Booking, id=booking_id)
    if request.method == 'POST':
        booking.status = 'DELAYED'
        booking.delay_info = request.POST.get('delay_info', 'Operational reasons')
        booking.save()
        send_booking_email(booking)
    return redirect('admin_request_dashboard')

@login_required
def track_flight_view(request):
    """
    Radar simulation view for flight tracking.
    """
    flight_data = None
    if request.method == 'POST':
        carrier = request.POST.get('carrier_code', '').upper().strip()
        number = request.POST.get('flight_number', '').strip()
        flight_data = {
            'flightDesignator': {'carrierCode': carrier, 'flightNumber': number},
            'flightPoints': [
                {'iataCode': 'DEL', 'city': 'New Delhi', 'coords': '[28.5562, 77.1000]'},
                {'iataCode': 'BOM', 'city': 'Mumbai', 'coords': '[19.0896, 72.8656]'}
            ],
            'status': 'EN-ROUTE', 'progress': 45, 'altitude': 34000, 'speed': 840, 'is_real_time': False
        }
    return render(request, 'booking/track_flight.html', {'flight_data': flight_data})