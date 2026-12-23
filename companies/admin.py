
from django.contrib import admin
from django.utils import timezone

from .models import CompanyProfile


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):

    list_display = (
        "company_name",
        "owner",
        "industry",
        "location",
        "email",
        "verification_status",
        "created_at",
    )

    search_fields = (
        "company_name",
        "owner__username",
        "industry",
        "location",
        "email",
        "gstin",
        "cin",
    )

    list_filter = (
        "verification_status",
        "industry",
        "location",
        "created_at",
    )

    ordering = ("company_name",)

    readonly_fields = (
        "created_at",
        "updated_at",
        "verification_submitted_at",
        "reviewed_at",
    )

    fieldsets = (
        ("Company Information", {
            "fields": (
                "owner",
                "company_name",
                "tagline",
                "website",
                "email",
                "phone",
                "industry",
                "location",
                "registered_address",
                "description",
                "logo",
            )
        }),

        ("Business Verification", {
            "fields": (
                "gstin",
                "cin",
                "verification_document",
                "verification_status",
                "admin_notes",
                "verification_submitted_at",
                "reviewed_at",
            )
        }),

        ("Timestamps", {
            "fields": (
                "created_at",
                "updated_at",
            )
        }),
    )

    actions = [
        "approve_companies",
        "reject_companies",
    ]

    @admin.action(description="Approve selected companies")
    def approve_companies(self, request, queryset):
        updated = queryset.update(
            verification_status="Approved",
            reviewed_at=timezone.now(),
            admin_notes="Approved by admin."
        )

        self.message_user(
            request,
            f"{updated} company(s) approved successfully."
        )

    @admin.action(description="Reject selected companies")
    def reject_companies(self, request, queryset):
        updated = queryset.update(
            verification_status="Rejected",
            reviewed_at=timezone.now(),
            admin_notes="Rejected by admin. Please review the company details."
        )

        self.message_user(
            request,
            f"{updated} company(s) rejected."
        )
