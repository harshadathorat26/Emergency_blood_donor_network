from django.contrib import admin

from .models import Donor, BloodRequest,DonorResponse
# Register your models here.

class DonorAdmin(admin.ModelAdmin):
    list_display = ('user', 'blood_group', 'city', 'last_donated', 'is_available', 'latitude', 'longitude')
    list_filter = ('blood_group', 'city', 'is_available')
    search_fields = ('user__username', 'city')

class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ('patient_name', 'blood_group', 'hospital_name', 'city', 'is_fulfilled', 'created_at')
    list_filter = ('blood_group', 'city', 'is_fulfilled')
    search_fields = ('patient_name', 'hospital_name', 'city')

class DonorResponseAdmin(admin.ModelAdmin):
    list_display = ('request', 'donor')
    list_filter = ('request', 'donor')
    search_fields = ('request__patient_name', 'donor__user__username')

admin.site.register(Donor, DonorAdmin)
admin.site.register(BloodRequest, BloodRequestAdmin)
admin.site.register(DonorResponse, DonorResponseAdmin)