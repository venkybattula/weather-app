import requests
from django.shortcuts import render
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse
from datetime import datetime
import json

def index(request):
    """Homepage with the weather search form"""
    return render(request, 'weather/index.html')

def get_weather(request):
    """Fetch and display weather data and 5-day forecast for the specified city"""
    if request.method == 'POST':
        city = request.POST.get('city', '').strip()
        
        if not city:
            messages.error(request, 'Please enter a city name.')
            return render(request, 'weather/index.html')
        
        try:
            api_key = settings.OPENWEATHER_API_KEY
            
            # Get current weather data
            current_url = f"{settings.OPENWEATHER_API_URL}?q={city}&appid={api_key}&units=metric"
            current_response = requests.get(current_url, timeout=10)
            
            if current_response.status_code == 200:
                current_data = current_response.json()
                
                # Extract current weather information
                weather_data = {
                    'city': current_data['name'],
                    'country': current_data['sys']['country'],
                    'temperature': round(current_data['main']['temp']),
                    'description': current_data['weather'][0]['description'].title(),
                    'icon': current_data['weather'][0]['icon'],
                    'humidity': current_data['main']['humidity'],
                    'pressure': current_data['main']['pressure'],
                    'feels_like': round(current_data['main']['feels_like']),
                    'wind_speed': current_data['wind']['speed'],
                    'visibility': current_data.get('visibility', 0) / 1000,  # Convert to km
                    'lat': current_data['coord']['lat'],
                    'lon': current_data['coord']['lon'],
                }
                
                # Get 5-day forecast data
                forecast_url = f"{settings.OPENWEATHER_FORECAST_URL}?q={city}&appid={api_key}&units=metric"
                forecast_response = requests.get(forecast_url, timeout=10)
                
                forecast_data = []
                if forecast_response.status_code == 200:
                    forecast_json = forecast_response.json()
                    
                    # Group forecast data by date and get daily forecasts
                    daily_forecasts = {}
                    for item in forecast_json['list']:
                        date = datetime.fromtimestamp(item['dt']).strftime('%Y-%m-%d')
                        
                        if date not in daily_forecasts:
                            daily_forecasts[date] = {
                                'date': datetime.fromtimestamp(item['dt']).strftime('%A, %b %d'),
                                'temp_min': item['main']['temp_min'],
                                'temp_max': item['main']['temp_max'],
                                'description': item['weather'][0]['description'].title(),
                                'icon': item['weather'][0]['icon'],
                                'humidity': item['main']['humidity'],
                                'wind_speed': item['wind']['speed'],
                            }
                        else:
                            # Update min/max temperatures
                            daily_forecasts[date]['temp_min'] = min(
                                daily_forecasts[date]['temp_min'], 
                                item['main']['temp_min']
                            )
                            daily_forecasts[date]['temp_max'] = max(
                                daily_forecasts[date]['temp_max'], 
                                item['main']['temp_max']
                            )
                    
                    # Convert to list and take first 5 days
                    forecast_data = list(daily_forecasts.values())[:5]
                    
                    # Round temperatures
                    for day in forecast_data:
                        day['temp_min'] = round(day['temp_min'])
                        day['temp_max'] = round(day['temp_max'])
                
                context = {
                    'weather': weather_data,
                    'forecast': forecast_data,
                    'api_key': api_key  # For map integration
                }
                
                return render(request, 'weather/weather_result.html', context)
            
            elif current_response.status_code == 404:
                messages.error(request, f'City "{city}" not found. Please check the spelling and try again.')
            else:
                messages.error(request, 'Unable to fetch weather data. Please try again later.')
                
        except requests.exceptions.Timeout:
            messages.error(request, 'Request timed out. Please try again.')
        except requests.exceptions.RequestException:
            messages.error(request, 'Network error. Please check your internet connection.')
        except KeyError as e:
            messages.error(request, 'Error processing weather data. Please try again.')
        except Exception as e:
            messages.error(request, 'An unexpected error occurred. Please try again.')
    
    return render(request, 'weather/index.html')