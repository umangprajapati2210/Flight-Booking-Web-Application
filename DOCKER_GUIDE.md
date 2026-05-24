# Docker Setup Guide for Flight Booking Web Application

## Quick Start

### Build and Run with Docker Compose

1. **Copy environment variables:**
   ```bash
   cp .env.example .env
   ```
   Fill in your actual API credentials in `.env` file.

2. **Build and run the application:**
   ```bash
   docker-compose up -d
   ```

3. **Run migrations (first time only):**
   ```bash
   docker-compose exec web python manage.py migrate
   ```

4. **Create superuser for admin panel:**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

5. **Access the application:**
   - Application: http://localhost:8000
   - Admin panel: http://localhost:8000/admin

## Docker Compose Commands

### Common Commands

```bash
# Start services
docker-compose up

# Start in background
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f web

# Run command in web container
docker-compose exec web python manage.py createsuperuser

# Remove all data and rebuild
docker-compose down -v
docker-compose up -d
```

## Building Docker Image Manually

### Build the image:
```bash
docker build -t flight-booking:latest .
```

### Run the container:
```bash
docker run -it \
  -p 8000:8000 \
  -e AMADEUS_API_KEY=your_key \
  -e AMADEUS_API_SECRET=your_secret \
  -e EMAIL_HOST_USER=your_email@gmail.com \
  -e EMAIL_HOST_PASSWORD=your_app_password \
  -e TWILIO_ACCOUNT_SID=your_twilio_sid \
  -e TWILIO_AUTH_TOKEN=your_twilio_token \
  flight-booking:latest
```

## Production Setup

For production deployment, update `Dockerfile`:

1. Change `DEBUG` to `False` in settings
2. Use a production server like Gunicorn
3. Set up proper database (PostgreSQL recommended)
4. Configure allowed hosts

### Production Dockerfile Example

```dockerfile
# Use production server
RUN pip install gunicorn

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "flightbooking.wsgi:application"]
```

## Environment Variables

Required environment variables in `.env`:

```
AMADEUS_API_KEY=your_key
AMADEUS_API_SECRET=your_secret
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE_NUMBER=+1234567890
```

## Troubleshooting

### Port already in use
```bash
# Change port in docker-compose.yml
# From: "8000:8000"
# To: "8001:8000"
```

### Database issues
```bash
# Reset database
docker-compose down -v
docker-compose up -d
docker-compose exec web python manage.py migrate
```

### View container logs
```bash
docker-compose logs -f web
```

## Database Migration (PostgreSQL)

To use PostgreSQL instead of SQLite:

1. Uncomment PostgreSQL section in `docker-compose.yml`
2. Update `DATABASES` in `flightbooking/settings.py`:
   ```python
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.postgresql',
           'NAME': 'flight_booking',
           'USER': os.getenv('DB_USER', 'postgres'),
           'PASSWORD': os.getenv('DB_PASSWORD'),
           'HOST': 'db',
           'PORT': '5432',
       }
   }
   ```
3. Install psycopg2 in requirements: `psycopg2-binary>=2.9`
4. Rebuild: `docker-compose up -d --build`

## Docker Hub Deployment

Build for Docker Hub:
```bash
docker build -t yourusername/flight-booking:latest .
docker push yourusername/flight-booking:latest
```
