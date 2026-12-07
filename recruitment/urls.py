from django.urls import path

from . import views

app_name = "recruitment"

urlpatterns = [
    path("", views.job_list_view, name="job_list"),
    path("<int:job_id>/", views.job_detail_view, name="job_detail"),
    path("<int:job_id>/apply/", views.apply_view, name="apply"),
]
