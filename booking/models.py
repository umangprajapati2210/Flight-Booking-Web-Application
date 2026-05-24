from django.db import models
from django.contrib.auth.models import User

class Airport(models.Model):
    """
    Stores global airport information fetched from the Amadeus API.
    """
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    country = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.city} ({self.code})"

class Booking(models.Model):
    """
    Represents a flight reservation made by a user.
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('WAITING_FOR_APPROVAL', 'Waiting for Admin Approval'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLATION_REQUESTED', 'Cancellation Requested'),
        ('CANCELLED', 'Cancelled'),
        ('DELAYED', 'Delayed'),
    ]

    # Updated Cabin Categories
    CABIN_CHOICES = [
        ('ECONOMY', 'Economy'),
        ('PREMIUM_ECONOMY', 'Premium Economy'),
        ('BUSINESS', 'Business Class'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    contact_email = models.EmailField(max_length=255, null=True, blank=True)
    contact_phone = models.CharField(max_length=20, null=True, blank=True)
    
    pnr_number = models.CharField(max_length=10, unique=True)
    booking_date = models.DateTimeField(auto_now_add=True)
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    flight_details = models.JSONField()
    
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='PENDING')
    cabin_class = models.CharField(max_length=25, choices=CABIN_CHOICES, default='ECONOMY')
    meal_included = models.BooleanField(default=False)
    payment_id = models.CharField(max_length=100, blank=True, null=True)

    delay_info = models.CharField(max_length=100, blank=True, null=True, help_text="e.g. 2 Hours")
    new_departure_time = models.DateTimeField(blank=True, null=True)
    new_arrival_time = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.pnr_number} - {self.status}"

class Passenger(models.Model):
    """
    Stores details for each traveler associated with a booking.
    """
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='passengers')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    age = models.IntegerField()
    gender = models.CharField(max_length=10)
    seat = models.CharField(max_length=10, blank=True, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.seat if self.seat else 'No Seat'})"