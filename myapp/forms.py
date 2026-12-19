from django import forms
from .models import Donor, BloodRequest

class DonorForm(forms.ModelForm):
    class Meta:
        model = Donor
        fields = ["city", "phone", "blood_group", "last_donated", "is_available"]
        widgets = {
            # shows a calendar picker in the browser
            'last_donated': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if not phone.isdigit() or len(phone) != 10:
            raise forms.ValidationError("Enter a valid 10-digit phone number.")
        return phone


class BloodRequestForm(forms.ModelForm):
    class Meta:
        model = BloodRequest
        fields = ["patient_name", "blood_group", "hospital_name", "city", "contact_no"]

    def clean_contact_no(self):
        contact = self.cleaned_data['contact_no']
        if not contact.isdigit() or len(contact) != 10:
            raise forms.ValidationError("Enter a valid 10-digit contact number.")
        return contact
