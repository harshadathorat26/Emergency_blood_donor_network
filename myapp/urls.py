from . import proximity, views
from django.urls import path

urlpatterns = [
    path('requests/<int:request_id>/donors/', proximity.interested, name='interested_donors'),
    path('requests/<int:request_id>/position/', proximity.share_position, name='share_position'),
    path('', views.donor_list, name='donor_list'),
    path('donors/register/', views.register_donor, name='register_donor'),
    path('requests/', views.request_list, name='request_list'),
    path('requests/create/', views.create_request, name='create_request'),
    path('requests/<int:request_id>/respond/', views.respond_to_request, name='respond_to_request'),
    path("requests/<int:request_id>/fulfilled/", views.mark_fulfilled, name="mark_fulfilled"),
    path('signup/', views.signup, name='signup'),
]