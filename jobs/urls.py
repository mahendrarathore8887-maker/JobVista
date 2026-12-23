
from django.urls import path
from . import views

urlpatterns = [
    path("", views.job_list, name="job_list"),

    path("saved-jobs/", views.saved_jobs, name="saved_jobs"),
    path("save-job/<int:job_id>/", views.toggle_saved_job, name="toggle_saved_job"),

    path("recruiter/", views.recruiter_dashboard, name="recruiter_dashboard"),
    path("recruiter/applications/", views.recruiter_applications, name="recruiter_applications"),

    path("my-applications/", views.my_applications, name="my_applications"),
    path("candidate-profile/", views.candidate_profile, name="candidate_profile"),

    # Secure Resume Access
    path(
        "application/<int:application_id>/resume/",
        views.application_resume,
        name="application_resume"
    ),
    path(
        "candidate-profile/<int:profile_id>/resume/",
        views.candidate_resume,
        name="candidate_resume"
    ),

    path("post/", views.post_job, name="post_job"),
    path("edit/<int:job_id>/", views.edit_job, name="edit_job"),
    path("delete/<int:job_id>/", views.delete_job, name="delete_job"),
    path("toggle-status/<int:job_id>/", views.toggle_job_status, name="toggle_job_status"),

    path("<int:job_id>/apply/", views.apply_job, name="apply_job"),
    path("<int:job_id>/", views.job_detail, name="job_detail"),
]
