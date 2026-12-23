
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from .models import Job, JobApplication


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "title",
        "company",
        "location",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "job_type",
        "work_mode",
    )

    search_fields = (
        "title",
        "company",
        "location",
    )

    ordering = ("-created_at",)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "full_name",
        "email",
        "phone",
        "job_id",
        "status",
        "resume_link",
        "applied_at",
    )

    list_filter = (
        "status",
        "applied_at",
    )

    search_fields = (
        "full_name",
        "email",
        "phone",
    )

    ordering = ("-applied_at",)

    list_editable = ("status",)

    readonly_fields = ("applied_at", "resume_link")

    @admin.display(description="Resume")
    def resume_link(self, obj):
        if obj.resume:
            resume_url = reverse(
                "application_resume",
                args=[obj.pk]
            )

            return format_html(
                '<a href="{}" target="_blank" rel="noopener noreferrer">'
                'View Resume</a>',
                resume_url
            )

        return "No Resume"
