from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db.models import Case, Count, F, Q, Value, When
from django.views.decorators.cache import never_cache
from .forms import BloodRequestForm, DonorForm
from .proximity import clear_positions
from .geo import geocode_city, haversine_km
from .models import BloodRequest, Donor, DonorResponse


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect('request_list')
    else:
        form = UserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})


@login_required
@never_cache
def register_donor(request):
    donor = Donor.objects.filter(user=request.user).first()
    if request.method == 'POST':
        form = DonorForm(request.POST, instance=donor)
        if form.is_valid():
            donor = form.save(commit=False)
            donor.user = request.user
            if (not donor.pk or 'city' in form.changed_data
                    or donor.latitude is None or donor.longitude is None):
                coords = geocode_city(donor.city)
                # Clear the old coordinates if the new city cannot be found.
                donor.latitude, donor.longitude = coords or (None, None)
                if coords is None:
                    messages.info(request, 'Location not found, you will still appear in city searches')
            donor.save()
            messages.success(request, 'Donor profile saved.')
            return redirect('request_list')
    else:
        form = DonorForm(instance=donor)
    return render(request, 'register_donor.html', {'form': form})


@login_required
@never_cache
def donor_list(request):
    if not (request.user.is_staff and request.user.has_perm('myapp.view_donor')):
        return redirect('request_list')
    cutoff = timezone.localdate() - timedelta(days=90)
    donors = Donor.objects.select_related('user').filter(
        Q(last_donated__isnull=True) | Q(last_donated__lte=cutoff),
        is_available=True,
    )
    city = request.GET.get('city', '').strip()
    selected_group = request.GET.get('blood_group', '')
    if selected_group:
        donors = donors.filter(blood_group=selected_group)

    coords = geocode_city(city) if city else None
    if coords is not None:
        missing = Q(latitude__isnull=True) | Q(longitude__isnull=True)
        nearby = list(donors.exclude(missing))
        for donor in nearby:
            distance = haversine_km(*coords, donor.latitude, donor.longitude)
            donor.distance_km = round(distance, 1)
        nearby.sort(key=lambda donor: donor.distance_km)

        # Keep local profiles visible even before geocoding succeeds.
        for donor in donors.filter(missing, city__icontains=city):
            donor.distance_km = None
            nearby.append(donor)
        donors = nearby
    elif city:
        donors = donors.filter(city__icontains=city)

    return render(request, 'donor_list.html', {
        'donors': donors,
        'city': city,
        'selected_group': selected_group,
        'blood_groups': [value for value, label in Donor.BLOOD_GROUPS],
        'sorted_by_distance': coords is not None,
    })


@login_required
@never_cache
def create_request(request):
    if request.method == 'POST':
        form = BloodRequestForm(request.POST)
        if form.is_valid():
            blood_request = form.save(commit=False)
            blood_request.requested_by = request.user
            blood_request.save()
            messages.success(request, 'Blood request posted.')
            return redirect('request_list')
    else:
        form = BloodRequestForm()
    return render(request, 'create_request.html', {'form': form})


@login_required
@never_cache
def request_list(request):

    requests = BloodRequest.objects.annotate(
        patient=Case(
            When(
                requested_by=request.user,
                then=F('patient_name')
            ),
            default=Value('Private')
        ),
        contact=Case(
            When(
                requested_by=request.user,
                then=F('contact_no')
            ),
            default=Value('Private')
        ),
        response_count=Count('donorresponse'),
    ).values(
        'id',
        'patient',
        'contact',
        'blood_group',
        'hospital_name',
        'city',
        'created_at',
        'is_fulfilled',
        'requested_by_id',
        'response_count'
    ).order_by('is_fulfilled', '-created_at')

    city = request.GET.get('city', '').strip()

    if city:
        requests = requests.filter(city__icontains=city)

    mine = request.GET.get('mine') == '1'
    if mine:
        requests = requests.filter(requested_by_id=request.user.pk)

    # Requests already responded to
    responded_ids = set(
        DonorResponse.objects.filter(
            donor__user=request.user
        ).values_list('request_id', flat=True)
    )

    return render(request, 'request_list.html', {
        'requests': requests, 'mine': mine,
        'city': city,
        'responded_ids': responded_ids,
        'is_donor': Donor.objects.filter(
            user=request.user
        ).exists(),
    })


@login_required
@never_cache
@require_POST
def respond_to_request(request, request_id):
    donor = Donor.objects.filter(user=request.user).first()
    if donor is None:
        messages.error(request, 'Please register as a donor first.')
        return redirect('register_donor')
    blood_request = get_object_or_404(BloodRequest, id=request_id)
    if blood_request.is_fulfilled:
        messages.error(request, 'This request is already fulfilled.')
    elif blood_request.requested_by == request.user:
        messages.error(request, 'You cannot respond to your own request.')
    else:
        DonorResponse.objects.get_or_create(request=blood_request, donor=donor)
        messages.success(request, 'Response recorded. You can now share your live distance on this request.')
        return redirect(f"{reverse('request_list')}#request-{request_id}")
    return redirect('request_list')


@login_required
@require_POST
def mark_fulfilled(request, request_id):
    blood_request = get_object_or_404(BloodRequest, id=request_id, requested_by=request.user)
    blood_request.is_fulfilled = True
    blood_request.save(update_fields=['is_fulfilled'])
    clear_positions(blood_request)
    messages.success(request, 'Request marked as fulfilled.')
    return redirect('request_list')
