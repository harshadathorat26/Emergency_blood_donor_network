from . import views
from django.contrib import admin
from django.urls  import path

urlpatterns = [
    path('', views.donor_list, name='donor_list'),
    # path('donors/', views.donor_list, name='donor_list'),
    path('donors/register/', views.register_donor, name='register_donor'),
    path('requests/', views.request_list, name='request_list'),
    path('requests/create/', views.create_request, name='create_request'),
    path('requests/<int:request_id>/respond/', views.respond_to_request, name='respond_to_request'),
    path('signup/', views.signup, name='signup'),
]