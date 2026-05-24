Flight Booker - Django Web Application

A full-stack flight reservation system using Python/Django and the Amadeus GDS API.

Features

User Authentication: Registration and Login.

Real-Time Search: Fetches live flight data using Amadeus API.

Searchable Dropdowns: Integrated with Choices.js for airport selection.

Multi-Passenger Booking: Supports Adults and Children with age validation.

Payment Gateway: Simulated secure checkout with loading states.

Electronic Tickets: Unique PNR generation and printable ticket receipt.

Setup Instructions

Install Dependencies:

pip install -r requirements.txt


Database Setup:

python manage.py makemigrations
python manage.py migrate


Fetch Airport Data:
(Ensure Amadeus API keys are in settings.py)

python manage.py fetch_airports


Run Server:

python manage.py runserver


API Credentials

You must obtain API credentials from Amadeus for Developers and add them to your settings.py:

AMADEUS_API_KEY

AMADEUS_API_SECRET