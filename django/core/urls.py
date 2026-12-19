from django.urls import path

from . import consultation_views, hospital_views, hospitalization_views, patient_views, views, visit_views

urlpatterns = [
    path("health", views.health),
    path("me", views.me),
    path("patients", patient_views.search_patients),
    path("patients/<int:patient_id>", patient_views.get_patient),
    path("consultations", consultation_views.create_consultation),
    path("consultations/<int:consultation_id>", consultation_views.consultation_detail),
    path("consultations/<int:consultation_id>/hospitalization", consultation_views.create_hospitalization),
    path("hospitals/first-level", hospital_views.first_level_hospitals),
    path("hospitalizations", hospitalization_views.list_hospitalizations),
    path("hospitalizations/<int:hospitalization_id>", hospitalization_views.get_hospitalization),
    path("hospitalizations/<int:hospitalization_id>/visits", hospitalization_views.designate_visit),
    path("visits/pending", visit_views.pending_visits),
    path("general-practitioners", hospitalization_views.list_general_practitioners),
]
