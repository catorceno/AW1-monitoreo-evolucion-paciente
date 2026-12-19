from django.urls import path

from . import consultation_views, hospital_views, patient_views, views

urlpatterns = [
    path("health", views.health),
    path("me", views.me),
    path("patients", patient_views.search_patients),
    path("patients/<int:patient_id>", patient_views.get_patient),
    path("consultations", consultation_views.create_consultation),
    path("consultations/<int:consultation_id>", consultation_views.consultation_detail),
    path("consultations/<int:consultation_id>/hospitalization", consultation_views.create_hospitalization),
    path("hospitals/first-level", hospital_views.first_level_hospitals),
]
