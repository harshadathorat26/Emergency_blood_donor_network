from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from .models import Donor, BloodRequest, DonorResponse
from .forms import DonorForm, BloodRequestForm


@login_required
def register_donor(request):
    if request.method == 'POST':
        form = DonorForm(request.POST)
        if form.is_valid():
            donor = form.save(commit=False)
            donor.user = request.user
            donor.save()
            return redirect('donor_list')
    else:
        form = DonorForm()
    return render(request, 'register_donor.html', {'form': form})

@login_required
def donor_list(request):
    donors = Donor.objects.filter(is_available=True)

    city = request.GET.get('city')
    blood_group = request.GET.get('blood_group')

    if city:
        donors = donors.filter(city__icontains=city)
    if blood_group:
        donors = donors.filter(blood_group=blood_group)

    return render(request, 'donor_list.html', {'donors': donors})


@login_required
def create_request(request):
    if request.method == 'POST':
        form = BloodRequestForm(request.POST)
        if form.is_valid():
            blood_request = form.save(commit=False)
            blood_request.requested_by = request.user
            blood_request.save()
            return redirect('request_list')
    else:
        form = BloodRequestForm()
    return render(request, 'create_request.html', {'form': form})

@login_required
def request_list(request):
    requests = BloodRequest.objects.all()

    city = request.GET.get('city')
    if city:
        requests = requests.filter(city__icontains=city)

    return render(request, 'request_list.html', {'requests': requests})


@login_required
def respond_to_request(request, request_id):
    blood_request = get_object_or_404(BloodRequest, id=request_id)
    donor = request.user.donor
    DonorResponse.objects.get_or_create(request=blood_request, donor=donor)
    return redirect('request_list')

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('donor_list')
    else:
        form = UserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})