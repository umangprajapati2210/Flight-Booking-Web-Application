import json
from django.contrib import admin
from django.conf import settings
from django.db.models import Sum
from django.urls import path
from django.shortcuts import render
from django.utils import timezone
from collections import Counter
from datetime import datetime

from .models import Booking, Passenger, Airport
from .utils import assign_seats_near_each_other
from .emails import send_booking_email

# Safely import the SMS notification utility
try:
    from .sms import send_sms_notification
except ImportError:
    send_sms_notification = None

class PassengerInline(admin.TabularInline):
    """
    Shows passenger list inside the booking detail page.
    """
    model = Passenger
    extra = 0
    fields = ('first_name', 'last_name', 'age', 'gender', 'seat')
    readonly_fields = ('seat',) 

@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ('code', 'city', 'name', 'country')
    search_fields = ('code', 'city', 'name')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    """
    Main Booking administration with integrated Business Intelligence.
    """
    # Ensure these fields match your models.py exactly
    list_display = ('pnr_number', 'user', 'contact_phone', 'status', 'total_cost', 'booking_date')
    list_filter = ('status', 'booking_date', 'cabin_class')
    search_fields = ('pnr_number', 'user__username', 'contact_phone')
    inlines = [PassengerInline]
    
    # Points to your custom change_list with the blue analytics button
    change_list_template = "admin/booking/booking_change_list.html"

    fieldsets = (
        ('Approval & Notifications', {
            'fields': ('status',),
            'description': "Changing status triggers automated Email + SMS alerts."
        }),
        ('Flight Delay Details', {
            'fields': ('delay_info', 'new_departure_time', 'new_arrival_time'),
            'description': "Fill these fields only if the status is set to 'DELAYED'."
        }),
        ('Contact Information', {
            'fields': ('contact_email', 'contact_phone')
        }),
        ('Reservation Details', {
            'fields': ('user', 'pnr_number', 'total_cost', 'cabin_class', 'meal_included', 'flight_details', 'payment_id')
        }),
    )

    def get_urls(self):
        """
        Registers the custom analytics endpoint in the admin URL map.
        """
        urls = super().get_urls()
        custom_urls = [
            path('analytics/', self.admin_site.admin_view(self.analytics_view), name='booking_analytics'),
        ]
        return custom_urls + urls

    def analytics_view(self, request):
        """
        The backend logic for the Dashboard in your Canvas.
        Calculates revenue, popular routes, and monthly trends.
        """
        # Filter for revenue-generating statuses
        confirmed_bookings = Booking.objects.filter(status__in=['CONFIRMED', 'DELAYED'])
        
        # 1. High-level KPI Stats
        total_revenue = confirmed_bookings.aggregate(Sum('total_cost'))['total_cost__sum'] or 0
        total_bookings = confirmed_bookings.count()
        current_year = timezone.now().year

        # 2. Monthly Revenue Data (Current Year)
        monthly_stats = []
        for month in range(1, 13):
            rev = confirmed_bookings.filter(
                booking_date__year=current_year, 
                booking_date__month=month
            ).aggregate(Sum('total_cost'))['total_cost__sum'] or 0
            
            if rev > 0:
                monthly_stats.append({
                    'month': datetime(current_year, month, 1).strftime('%B'),
                    'revenue': rev
                })

        # 3. Processing JSON flight_details safely for Airlines and Routes
        airline_counter = Counter()
        route_counter = Counter()

        for b in confirmed_bookings:
            fd = b.flight_details
            # Handle potential string or None types
            if fd is None: continue
            if isinstance(fd, str):
                try: fd = json.loads(fd)
                except: fd = {}
            
            airline = fd.get('airline_name', 'Unknown Airline')
            dep = fd.get('departure_airport', '???')
            arr = fd.get('arrival_airport', '???')
            
            airline_counter[airline] += 1
            route_counter[f"{dep} ➔ {arr}"] += 1

        context = {
            **self.admin_site.each_context(request),
            'title': "Flight Booker Analytics",
            'total_revenue': total_revenue,
            'total_bookings': total_bookings,
            'monthly_stats': monthly_stats,
            'top_airlines': airline_counter.most_common(5),
            'top_routes': route_counter.most_common(5),
            'current_year': current_year,
        }
        
        return render(request, 'admin/booking/analytics.html', context)

    def save_model(self, request, obj, form, change):
        """
        Automatic trigger for emails and SMS when status changes.
        """
        old_status = None
        if change:
            try:
                old_status = Booking.objects.get(pk=obj.pk).status
            except Booking.DoesNotExist:
                pass

        super().save_model(request, obj, form, change)

        # Trigger logic only if status has changed
        if obj.status != old_status:
            if obj.status == 'CONFIRMED':
                assign_seats_near_each_other(obj)
                send_booking_email(obj)
                if send_sms_notification:
                    send_sms_notification(obj)
                self.message_user(request, f"Confirmation sent for {obj.pnr_number}")

            elif obj.status == 'CANCELLED':
                send_booking_email(obj)
                if send_sms_notification:
                    send_sms_notification(obj)
                self.message_user(request, f"Cancellation alerts sent for {obj.pnr_number}", level='WARNING')

            elif obj.status == 'DELAYED':
                if not obj.delay_info:
                    self.message_user(request, "Warning: Flight marked as Delayed but no Delay Info provided.", level='ERROR')
                send_booking_email(obj)
                if send_sms_notification:
                    send_sms_notification(obj)
                self.message_user(request, f"Delay notification sent for {obj.pnr_number}", level='INFO')