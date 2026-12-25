
from django.conf import settings
from django.db import models
from cloudinary_storage.storage import MediaCloudinaryStorage


class CompanyProfile(models.Model):

    VERIFICATION_STATUS = [
        ("Draft", "Draft"),
        ("Pending", "Pending Approval"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_profile"
    )

    company_name = models.CharField(
        max_length=150,
        unique=True
    )

    tagline = models.CharField(
        max_length=250,
        blank=True
    )

    website = models.URLField(
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    industry = models.CharField(
        max_length=100,
        blank=True
    )

    location = models.CharField(
        max_length=150,
        blank=True
    )

    description = models.TextField(
        blank=True
    )

    # Public company logo stored on Cloudinary
    logo = models.ImageField(
        storage=MediaCloudinaryStorage(),
        upload_to="company_logos/",
        blank=True,
        null=True
    )

    # Private company verification document.
    # Existing default storage is preserved.
    registered_address = models.TextField(
        blank=True
    )

    gstin = models.CharField(
        max_length=15,
        blank=True
    )

    cin = models.CharField(
        max_length=21,
        blank=True
    )

    verification_document = models.FileField(
        upload_to="company_verification_docs/",
        blank=True,
        null=True
    )

    # Admin Verification
    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_STATUS,
        default="Draft"
    )

    admin_notes = models.TextField(
        blank=True
    )

    verification_submitted_at = models.DateTimeField(
        blank=True,
        null=True
    )

    reviewed_at = models.DateTimeField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.company_name