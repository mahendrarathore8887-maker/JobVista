
from django.conf import settings
from django.db import models
from django.utils import timezone


class JobApplication(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_applications",
        null=True,
        blank=True
    )

    # Original Job ID retained for historical applications.
    legacy_job_id = models.IntegerField(
        null=True,
        blank=True
    )

    # New proper Job relationship.
    job = models.ForeignKey(
        "Job",
        on_delete=models.SET_NULL,
        related_name="applications",
        null=True,
        blank=True
    )

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=15)

    resume = models.FileField(upload_to="resumes/")
    cover_letter = models.TextField(blank=True)

    applied_at = models.DateTimeField(auto_now_add=True)

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Shortlisted", "Shortlisted"),
        ("Rejected", "Rejected"),
        ("Selected", "Selected"),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    def __str__(self):
        return f"{self.full_name} - {self.email}"


class Job(models.Model):

    JOB_TYPE_CHOICES = [
        ("Full Time", "Full Time"),
        ("Part Time", "Part Time"),
        ("Internship", "Internship"),
        ("Contract", "Contract"),
    ]

    WORK_MODE_CHOICES = [
        ("On-site", "On-site"),
        ("Remote", "Remote"),
        ("Hybrid", "Hybrid"),
    ]

    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posted_jobs"
    )

    company = models.CharField(max_length=150)
    title = models.CharField(max_length=200)
    location = models.CharField(max_length=150)
    salary = models.CharField(max_length=100)
    experience = models.CharField(max_length=100)

    job_type = models.CharField(
        max_length=30,
        choices=JOB_TYPE_CHOICES,
        default="Full Time"
    )

    work_mode = models.CharField(
        max_length=30,
        choices=WORK_MODE_CHOICES,
        default="On-site"
    )

    description = models.TextField()
    responsibilities = models.TextField()
    skills = models.TextField()
    qualification = models.TextField()

    application_deadline = models.DateField(
        null=True,
        blank=True,
        verbose_name="Last Date to Apply"
    )

    views_count = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_expired(self):
        if self.application_deadline:
            return self.application_deadline < timezone.localdate()
        return False

    @property
    def is_application_open(self):
        return self.is_active and not self.is_expired

    def __str__(self):
        return f"{self.title} - {self.company}"


class CandidateProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="candidate_profile"
    )

    phone = models.CharField(max_length=15, blank=True)
    education = models.CharField(max_length=200, blank=True)
    skills = models.TextField(blank=True)
    experience = models.CharField(max_length=100, blank=True)

    resume = models.FileField(
        upload_to="candidate_resumes/",
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - Candidate Profile"


class SavedJob(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_jobs"
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="saved_by_users"
    )

    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "job"],
                name="unique_saved_job_per_user"
            )
        ]
        ordering = ["-saved_at"]

    def __str__(self):
        return f"{self.user.username} - {self.job.title}"
