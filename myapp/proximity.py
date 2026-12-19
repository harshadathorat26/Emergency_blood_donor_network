"""Live positions are request-specific, short lived and never stored in donor profiles."""
from math import isfinite
import re
from threading import Lock
from time import time

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .geo import geocode_city, haversine_km
from .models import BloodRequest, Donor

LIFETIME = 60
RADII = (1, 2, 5, 10, 25, 50, 100, 250)
_lock = Lock()


def key(pk, uid):
    return f'position:{pk}:{uid}'


def clear_positions(record):
    users = record.donorresponse_set.values_list('donor__user_id', flat=True)
    with _lock:
        cache.delete_many([key(record.pk, uid) for uid in [record.requested_by_id, *users]])


@login_required
@never_cache
@require_POST
def share_position(request, request_id):
    record = get_object_or_404(BloodRequest, pk=request_id)
    uid = request.user.pk
    if uid != record.requested_by_id and not record.donorresponse_set.filter(donor__user_id=uid).exists():
        return JsonResponse({'error': 'Respond first.'}, status=403)

    token = request.POST.get('token', '')
    if not re.fullmatch('[a-f0-9]{32}', token):
        return JsonResponse({'error': 'Invalid sharing session.'}, status=400)
    location_key = key(record.pk, uid)
    stopped = f'{location_key}:stop:{token}'
    if request.POST.get('action') == 'stop':
        with _lock:
            # A late update from the stopped tab must not restart sharing.
            cache.set(stopped, True, 120)
            fix = cache.get(location_key)
            if fix and fix['token'] == token:
                cache.delete(location_key)
        return JsonResponse({'stopped': True})

    try:
        lat, lon, accuracy, age = [float(request.POST[name]) for name in
                                   ('lat', 'lon', 'accuracy', 'age')]
        if not (all(map(isfinite, (lat, lon, accuracy, age))) and
                -90 <= lat <= 90 and -180 <= lon <= 180 and accuracy >= 0 and 0 <= age <= 20):
            raise ValueError
    except (KeyError, ValueError, OverflowError):
        return JsonResponse({'error': 'Invalid or outdated reading.'}, status=400)

    with _lock:
        if cache.get(stopped) or not BloodRequest.objects.filter(pk=request_id, is_fulfilled=False).exists():
            return JsonResponse({'error': 'Sharing has ended.'}, status=409)
        cache.set(location_key, {'coords': (lat, lon), 'at': time() - age,
                                 'accuracy': accuracy, 'token': token}, LIFETIME - age)
    return JsonResponse({'active': True})


def get_fix(record, uid):
    if record.is_fulfilled:
        return None
    fix = cache.get(key(record.pk, uid))
    if fix and time() - fix['at'] < LIFETIME:
        return fix
    return None


@login_required
@never_cache
@require_GET
def interested(request, request_id):
    record = get_object_or_404(BloodRequest, pk=request_id, requested_by=request.user)
    group = request.GET.get('group', '')
    if group not in dict(Donor.BLOOD_GROUPS):
        group = ''
    radius = next((km for km in RADII if str(km) == request.GET.get('radius')), None)
    live_only = request.GET.get('live') == '1'
    city = request.GET.get('city', '').strip()[:50]
    donors = list(Donor.objects.filter(donorresponse__request=record).select_related('user').distinct())
    origin = get_fix(record, request.user.pk)
    center = origin['coords'] if origin else (geocode_city(record.city) if donors else None)
    rows = []
    live_count = 0
    for donor in donors:
        fix = get_fix(record, donor.user_id)
        both = bool(fix and origin)
        if both:
            live_count += 1
        if (live_only and not both) or (group and donor.blood_group != group):
            continue
        if city and city.casefold() not in donor.city.casefold():
            continue
        point = fix['coords'] if fix else (donor.latitude, donor.longitude)
        distance = None
        if center and None not in point:
            distance = haversine_km(*center, *point)
        if radius and (distance is None or distance > radius):
            continue
        # Expose distances and metadata only. Never send raw fixes to another client.
        rows.append({
            'id': donor.pk, 'name': donor.user.username, 'phone': donor.phone,
            'group': donor.blood_group, 'city': donor.city, 'available': donor.is_available,
            'distance': distance, 'live': both, 'device': bool(fix),
            'age': max(0, int(time() - fix['at'])) if fix else None,
            'accuracy': round(fix['accuracy']) if fix else None,
        })
    rows.sort(key=lambda row: (row['distance'] is None, row['distance'] or 0,
                               row['name'].casefold(), row['id']))
    context = {
        'record': record, 'rows': rows, 'total': len(donors), 'live_count': live_count,
        'origin_live': bool(origin), 'has_origin': bool(center),
        'origin_age': max(0, int(time() - origin['at'])) if origin else None,
        'groups': list(dict(Donor.BLOOD_GROUPS)), 'group': group, 'radii': RADII,
        'radius': radius, 'live_only': live_only, 'city': city,
    }
    fragment = request.headers.get('X-Donor-List') == 'refresh'
    return render(request, '_interested_rows.html' if fragment else 'interested.html', context)
