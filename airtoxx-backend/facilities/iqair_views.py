"""
IQAir API proxy views.
Proxies requests to the IQAir AirVisual API so the frontend never exposes the API key.
Fetches the API key from the EmailConfiguration model (Settings page).
"""

import logging
import urllib.request
import urllib.error
import json
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from accounts.authentication import CustomJWTAuthentication

logger = logging.getLogger(__name__)

IQAIR_BASE_URL = 'https://api.airvisual.com/v2'


def _get_iqair_api_key():
    """Fetch the IQAir API key from the database settings."""
    try:
        from enforcement.models import EmailConfiguration
        config = EmailConfiguration.objects.filter(id='default').first()
        if config and config.iqair_api_key:
            return config.iqair_api_key.strip()
    except Exception as e:
        logger.warning(f"Could not fetch IQAir API key from DB: {e}")
    return ''


def _proxy_request(url):
    """Make a GET request to the IQAir API and return parsed JSON."""
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'AirToxX/1.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='replace')
        logger.error(f"IQAir HTTP {e.code} error: {body}")
        return {'status': 'fail', 'data': {'message': f"HTTP {e.code}: {body}"}}
    except urllib.error.URLError as e:
        logger.error(f"IQAir connection error: {e}")
        return {'status': 'fail', 'data': {'message': f"Connection error: {e.reason}"}}
    except Exception as e:
        logger.error(f"IQAir proxy error: {e}")
        return {'status': 'fail', 'data': {'message': str(e)}}


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def iqair_states(request):
    """
    GET /api/facilities/iqair/states/?country=Pakistan
    Fetches a list of states/provinces in the given country that have IQAir stations.
    """
    user = _get_authenticated_user(request)
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    api_key = _get_iqair_api_key()
    if not api_key:
        return Response({
            'error': 'IQAir API key not configured. Add it in Settings.'
        }, status=status.HTTP_400_BAD_REQUEST)

    country = request.query_params.get('country', 'Pakistan')

    url = f"{IQAIR_BASE_URL}/states?country={urllib.request.quote(country)}&key={api_key}"
    result = _proxy_request(url)

    if result.get('status') == 'success':
        states = result.get('data', [])
        return Response({'status': 'success', 'data': states})
    else:
        msg = result.get('data', {}).get('message', 'Failed to fetch states')
        return Response({'error': msg}, status=status.HTTP_502_BAD_GATEWAY)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def iqair_cities(request):
    """
    GET /api/facilities/iqair/cities/?state=Punjab&country=Pakistan
    Fetches a list of cities in the given state that have IQAir stations.
    NOTE: The IQAir API REQUIRES a state parameter — country alone is not sufficient.
    """
    user = _get_authenticated_user(request)
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    api_key = _get_iqair_api_key()
    if not api_key:
        return Response({
            'error': 'IQAir API key not configured. Add it in Settings.'
        }, status=status.HTTP_400_BAD_REQUEST)

    country = request.query_params.get('country', 'Pakistan')
    state = request.query_params.get('state', '')

    if not state:
        return Response({
            'error': 'The state parameter is required. Use /iqair/states/ first to get a list of states.'
        }, status=status.HTTP_400_BAD_REQUEST)

    url = f"{IQAIR_BASE_URL}/cities?state={urllib.request.quote(state)}&country={urllib.request.quote(country)}&key={api_key}"
    result = _proxy_request(url)

    if result.get('status') == 'success':
        cities = result.get('data', [])
        return Response({'status': 'success', 'data': cities})
    else:
        msg = result.get('data', {}).get('message', 'Failed to fetch cities')
        return Response({'error': msg}, status=status.HTTP_502_BAD_GATEWAY)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def iqair_city_data(request):
    """
    GET /api/facilities/iqair/city-data/?city=Faisalabad&state=Punjab&country=Pakistan
    Fetches AQI data for a specific city from IQAir.
    """
    user = _get_authenticated_user(request)
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    api_key = _get_iqair_api_key()
    if not api_key:
        return Response({
            'error': 'IQAir API key not configured. Add it in Settings.'
        }, status=status.HTTP_400_BAD_REQUEST)

    city = request.query_params.get('city', '')
    state = request.query_params.get('state', '')
    country = request.query_params.get('country', 'Pakistan')

    if not city or not state:
        return Response({
            'error': 'Both city and state parameters are required'
        }, status=status.HTTP_400_BAD_REQUEST)

    url = f"{IQAIR_BASE_URL}/city?city={urllib.request.quote(city)}&state={urllib.request.quote(state)}&country={urllib.request.quote(country)}&key={api_key}"
    result = _proxy_request(url)

    if result.get('status') == 'success':
        data = result.get('data', {})
        current = data.get('current', {})
        pollution = current.get('pollution', {})
        return Response({
            'status': 'success',
            'data': {
                'city': data.get('city'),
                'state': data.get('state'),
                'country': data.get('country'),
                'location': data.get('location', {}),
                'aqi': pollution.get('aqius'),
                'aqi_category': _aqi_to_category(pollution.get('aqius')),
                'pm25': pollution.get('pm25'),
                'pm10': pollution.get('pm10'),
                'temperature': current.get('weather', {}).get('tp'),
                'humidity': current.get('weather', {}).get('hu'),
                'wind_speed': current.get('weather', {}).get('ws'),
            }
        })
    else:
        msg = result.get('data', {}).get('message', 'Failed to fetch city data')
        return Response({'error': msg}, status=status.HTTP_502_BAD_GATEWAY)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def iqair_nearest(request):
    """
    GET /api/facilities/iqair/nearest/?lat=31.4504&lon=73.1350
    Fetches AQI data for the nearest station to given coordinates.
    """
    user = _get_authenticated_user(request)
    if user.role not in ['super_admin', 'epa_authority']:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)

    api_key = _get_iqair_api_key()
    if not api_key:
        return Response({
            'error': 'IQAir API key not configured. Add it in Settings.'
        }, status=status.HTTP_400_BAD_REQUEST)

    lat = request.query_params.get('lat', '')
    lon = request.query_params.get('lon', '')

    if not lat or not lon:
        return Response({
            'error': 'Both lat and lon parameters are required'
        }, status=status.HTTP_400_BAD_REQUEST)

    url = f"{IQAIR_BASE_URL}/nearest_station?lat={lat}&lon={lon}&key={api_key}"
    result = _proxy_request(url)

    if result.get('status') == 'success':
        data = result.get('data', {})
        current = data.get('current', {})
        pollution = current.get('pollution', {})
        return Response({
            'status': 'success',
            'data': {
                'station': data.get('station'),
                'city': data.get('city'),
                'state': data.get('state'),
                'country': data.get('country'),
                'aqi': pollution.get('aqius'),
                'aqi_category': _aqi_to_category(pollution.get('aqius')),
                'pm25': pollution.get('pm25'),
                'pm10': pollution.get('pm10'),
                'temperature': current.get('weather', {}).get('tp'),
                'humidity': current.get('weather', {}).get('hu'),
            }
        })
    else:
        msg = result.get('data', {}).get('message', 'Failed to fetch nearest station')
        return Response({'error': msg}, status=status.HTTP_502_BAD_GATEWAY)


def _get_authenticated_user(request):
    """Helper to get authenticated user from JWT."""
    auth = CustomJWTAuthentication()
    user, token = auth.authenticate(request)
    return user


def _aqi_to_category(aqi):
    """Convert numeric AQI to category string."""
    if aqi is None:
        return None
    if aqi <= 50:
        return 'good'
    elif aqi <= 100:
        return 'moderate'
    elif aqi <= 150:
        return 'unhealthy_sensitive'
    elif aqi <= 200:
        return 'unhealthy'
    elif aqi <= 300:
        return 'very_unhealthy'
    else:
        return 'hazardous'
