from django.urls import path
from . import views

urlpatterns = [
    # --- Main Passenger Journey ---
    # Home Search Page
    path('', views.home_view, name='home'),
    
    # Flight Search Results with IATA and Date parameters
    path('search/<str:departure_code>/<str:arrival_code>/<str:flight_date>/', 
         views.search_results_view, name='search_results'),
    
    # Multi-Passenger Details and Seat Selection
    path('book/<str:flight_id>/', views.book_flight_view, name='book_flight'),
    
    # Payment Processing Step
    path('payment/<int:booking_id>/', views.payment_gateway_view, name='payment_gateway'),
    
    # Final Confirmation / Post-Payment Status Page
    path('confirmation/<int:booking_id>/', views.booking_confirmation_view, name='booking_confirmation'),

    # --- User Dashboard & Digital Documents ---
    # Personal Trips History
    path('my-bookings/', views.my_bookings_view, name='my_bookings'),
    
    # Request Cancellation and Refund
    path('cancel-booking/<int:booking_id>/', views.cancel_booking_view, name='cancel_booking'),
    
    # Digital Boarding Pass UI (Mobile-Ready)
    path('boarding-pass/<int:passenger_id>/', views.boarding_pass_view, name='boarding_pass'),
    
    # Official PDF Ticket Download
    path('download-ticket/<int:booking_id>/', views.download_ticket_pdf, name='download_ticket'),

    # --- Real-Time Radar ---
    # Live Flight Tracking Interface
    path('track-flight/', views.track_flight_view, name='track_flight'),

    # --- Administrative Management Panel ---
    # Central Dashboard for Approvals, Refunds, and Delays
    path('manage/dashboard/', views.admin_request_dashboard, name='admin_request_dashboard'),
    
    # Action: Approve Waiting Booking
    path('manage/approve/<int:booking_id>/', views.admin_approve_booking, name='admin_approve_booking'),
    
    # Action: Finalize Refund and Cancel
    path('manage/refund/<int:booking_id>/', views.admin_confirm_refund, name='admin_confirm_refund'),
    
    # Action: Mark Booking/Flight as Delayed
    path('manage/delay/<int:booking_id>/', views.admin_mark_delayed, name='admin_mark_delayed'),
]