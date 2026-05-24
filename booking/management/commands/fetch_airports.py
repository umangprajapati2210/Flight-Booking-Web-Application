import requests
import string
import time
from django.core.management.base import BaseCommand
from django.conf import settings
from booking.models import Airport

class Command(BaseCommand):
    help = 'Fetches airport data using the updated Model fields (code, city).'

    def get_token(self):
        url = "https://test.api.amadeus.com/v1/security/oauth2/token"
        data = {
            'grant_type': 'client_credentials',
            'client_id': settings.AMADEUS_API_KEY,
            'client_secret': settings.AMADEUS_API_SECRET
        }
        try:
            res = requests.post(url, data=data)
            return res.json()['access_token']
        except:
            return None

    def handle(self, *args, **options):
        token = self.get_token()
        if not token:
            self.stdout.write(self.style.ERROR("Could not get API token."))
            return

        self.stdout.write("Cleaning old data...")
        Airport.objects.all().delete()

        headers = {'Authorization': f'Bearer {token}'}
        count = 0
        
        # Searching common letters to fill the database
        for char in "ABCDEFGHIJKLMN":
            self.stdout.write(f"Fetching airports for letter: {char}")
            url = f"https://test.api.amadeus.com/v1/reference-data/locations?subType=AIRPORT&keyword={char}"
            
            try:
                response = requests.get(url, headers=headers).json()
                for item in response.get('data', []):
                    # CRITICAL FIX: Use 'code' instead of 'iata_code'
                    # Use 'city' instead of 'city_name'
                    Airport.objects.get_or_create(
                        code=item['iataCode'],
                        defaults={
                            'name': item.get('name', 'Unknown'),
                            'city': item.get('address', {}).get('cityName', 'Unknown'),
                            'country': item.get('address', {}).get('countryName', 'India')
                        }
                    )
                    count += 1
                time.sleep(0.2) # Small delay for API stability
            except Exception as e:
                self.stdout.write(f"Error on {char}: {e}")
                continue

        self.stdout.write(self.style.SUCCESS(f"Successfully added {count} airports!"))
