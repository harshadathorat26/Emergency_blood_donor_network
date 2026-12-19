from django.db import models
from django.contrib.auth.models import User
# Create your models here.

class Donor(models.Model):
    BLOOD_GROUPS=[('AB+','AB+'),('AB-','AB-'),('A+','A+'),('A-','A-'),('B+','B+'),('B-','B-'),('O+','O+'),('O-','O-')]

    user = models.OneToOneField(User,on_delete = models.CASCADE)
    city = models.CharField(max_length = 50)
    phone = models.CharField(max_length = 15)
    blood_group = models.CharField(choices=BLOOD_GROUPS,max_length = 3)
    last_donated = models.DateField(null = True ,blank = True)
    is_available = models.BooleanField(default = True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    def __str__(self):
        return self.user.username

class BloodRequest(models.Model): 
    requested_by = models.ForeignKey(User,on_delete = models.CASCADE)
    patient_name = models.CharField(max_length = 100)
    blood_group = models.CharField(choices = Donor.BLOOD_GROUPS, max_length = 3)
    hospital_name = models.CharField(max_length = 100)
    city = models.CharField(max_length = 50)
    contact_no = models.CharField(max_length = 15)
    is_fulfilled = models.BooleanField(default= False)
    created_at = models.DateTimeField(auto_now_add = True)
    def __str__(self):
        return self.patient_name

class DonorResponse(models.Model):
    request = models.ForeignKey(BloodRequest , on_delete = models.CASCADE)
    donor = models.ForeignKey(Donor,on_delete= models.CASCADE)
    def __str__(self):
        return f"{self.donor}->{self.request}"
    
