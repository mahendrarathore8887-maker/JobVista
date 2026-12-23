
from django.shortcuts import render, redirect, get_object_or_404
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Q, DecimalField, F
from django.db.models.functions import Cast
from pypdf import PdfReader
from django.http import FileResponse, Http404

from .models import Job, JobApplication, CandidateProfile, SavedJob
from companies.models import CompanyProfile
from .forms import JobPostForm, CandidateProfileForm

from accounts.decorators import (
    candidate_required,
    recruiter_required,
    login_required
)


# ------------------------------------------
# EMAIL NOTIFICATION HELPER
# ------------------------------------------

def send_jobvista_email(subject, message, recipient_email):

    if not recipient_email:
        return False

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=True
        )
        return True

    except Exception:
        # Email failure should not interrupt job application workflow.
        return False


# ------------------------------------------
# APPROVED COMPANY HELPERS
# ------------------------------------------

def get_approved_company(user):
    return CompanyProfile.objects.filter(
        owner=user,
        verification_status="Approved"
    ).first()


def get_approved_company_owners():
    return CompanyProfile.objects.filter(
        verification_status="Approved"
    ).values("owner_id")


def get_job_for_public(job_id):
    return get_object_or_404(
        Job.objects.filter(
            is_active=True,
            posted_by_id__in=get_approved_company_owners()
        ),
        id=job_id
    )


# ------------------------------------------
# PUBLIC JOB DETAIL + VIEWS COUNT
# ------------------------------------------

def job_detail(request, job_id):

    job = get_job_for_public(job_id)

    Job.objects.filter(
        id=job.id
    ).update(
        views_count=F("views_count") + 1
    )

    job.refresh_from_db()

    similar_jobs = Job.objects.filter(
        is_active=True,
        posted_by_id__in=get_approved_company_owners()
    ).exclude(
        id=job.id
    ).order_by("-created_at")[:3]

    can_apply = False

    if request.user.is_authenticated:

        has_candidate_role = request.user.user_roles.filter(
            role="Candidate"
        ).exists()

        has_recruiter_role = request.user.user_roles.filter(
            role="Recruiter"
        ).exists()

        can_apply = (
            has_candidate_role
            and not has_recruiter_role
            and job.is_application_open
        )

    is_saved = False

    if (
        request.user.is_authenticated
        and request.user.user_roles.filter(role="Candidate").exists()
        and not request.user.user_roles.filter(role="Recruiter").exists()
    ):
        is_saved = SavedJob.objects.filter(
            user=request.user,
            job=job
        ).exists()

    return render(request, "job_detail.html", {
        "job": job,
        "similar_jobs": similar_jobs,
        "is_saved": is_saved,
        "can_apply": can_apply,
    })


# ------------------------------------------
# PUBLIC JOB LIST WITH FILTERS + PAGINATION
# ------------------------------------------

@login_required
def job_list(request):

    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    experience = request.GET.get("experience", "").strip()
    category = request.GET.get("category", "").strip()
    job_type = request.GET.get("job_type", "").strip()
    work_mode = request.GET.get("work_mode", "").strip()
    salary_range = request.GET.get("salary_range", "").strip()
    sort = request.GET.get("sort", "latest").strip()

    jobs = Job.objects.filter(
        is_active=True,
        posted_by_id__in=get_approved_company_owners()
    )

    if q:
        jobs = jobs.filter(
            Q(title__icontains=q) |
            Q(company__icontains=q) |
            Q(skills__icontains=q)
        )

    if location:
        jobs = jobs.filter(location__icontains=location)

    if experience:
        jobs = jobs.filter(experience__icontains=experience)

    if job_type:
        jobs = jobs.filter(job_type=job_type)

    if work_mode:
        jobs = jobs.filter(work_mode=work_mode)

    category_keywords = {
        "Technology": [
            "python", "django", "developer", "software",
            "programming", "data", "tech", "engineer"
        ],
        "Marketing": [
            "marketing", "digital marketing", "seo",
            "social media", "sales"
        ],
        "Finance": [
            "finance", "accounting", "banking",
            "financial", "accountant"
        ],
        "Design": [
            "design", "designer", "ui", "ux",
            "graphic", "creative"
        ],
    }

    if category in category_keywords:

        category_filter = Q()

        for keyword in category_keywords[category]:
            category_filter |= (
                Q(title__icontains=keyword) |
                Q(skills__icontains=keyword)
            )

        jobs = jobs.filter(category_filter)

    if salary_range:

        jobs = jobs.annotate(
            salary_amount=Cast(
                "salary",
                output_field=DecimalField(
                    max_digits=14,
                    decimal_places=2
                )
            )
        )

        if salary_range == "below_15000":
            jobs = jobs.filter(salary_amount__lte=15000)

        elif salary_range == "15001_25000":
            jobs = jobs.filter(
                salary_amount__gt=15000,
                salary_amount__lte=25000
            )

        elif salary_range == "25001_40000":
            jobs = jobs.filter(
                salary_amount__gt=25000,
                salary_amount__lte=40000
            )

        elif salary_range == "40001_60000":
            jobs = jobs.filter(
                salary_amount__gt=40000,
                salary_amount__lte=60000
            )

        elif salary_range == "above_60000":
            jobs = jobs.filter(salary_amount__gt=60000)

    if sort == "oldest":
        jobs = jobs.order_by("created_at", "id")
    else:
        sort = "latest"
        jobs = jobs.order_by("-created_at", "-id")

    paginator = Paginator(jobs, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    saved_job_ids = []

    if (
        request.user.is_authenticated
        and request.user.user_roles.filter(role="Candidate").exists()
        and not request.user.user_roles.filter(role="Recruiter").exists()
    ):

        page_job_ids = [
            job.id for job in page_obj.object_list
        ]

        if page_job_ids:
            saved_job_ids = list(
                SavedJob.objects.filter(
                    user=request.user,
                    job_id__in=page_job_ids
                ).values_list("job_id", flat=True)
            )

    return render(request, "jobs.html", {
        "jobs": page_obj.object_list,
        "page_obj": page_obj,
        "paginator": paginator,
        "q": q,
        "location": location,
        "experience": experience,
        "category": category,
        "job_type": job_type,
        "work_mode": work_mode,
        "salary_range": salary_range,
        "sort": sort,
        "saved_job_ids": saved_job_ids,
    })


# ------------------------------------------
# CANDIDATE: SAVE / UNSAVE JOB
# ------------------------------------------

@candidate_required
def toggle_saved_job(request, job_id):

    if request.method != "POST":
        return redirect("job_list")

    job = get_job_for_public(job_id)

    saved_job = SavedJob.objects.filter(
        user=request.user,
        job=job
    )

    if saved_job.exists():
        saved_job.delete()
        messages.success(request, "Job removed from your saved jobs.")

    else:
        SavedJob.objects.get_or_create(
            user=request.user,
            job=job
        )
        messages.success(request, "Job saved successfully!")

    return redirect(request.META.get("HTTP_REFERER", "job_list"))


# ------------------------------------------
# CANDIDATE: MY SAVED JOBS
# ------------------------------------------

@candidate_required
def saved_jobs(request):

    saved_jobs = SavedJob.objects.filter(
        user=request.user,
        job__is_active=True,
        job__posted_by_id__in=get_approved_company_owners()
    ).select_related("job").order_by("-saved_at")

    return render(
        request,
        "saved_jobs.html",
        {"saved_jobs": saved_jobs}
    )


# ------------------------------------------
# CANDIDATE: APPLY FOR JOB + EMAIL NOTIFICATIONS
# ------------------------------------------

@candidate_required
def apply_job(request, job_id):

    job = get_job_for_public(job_id)

    if not job.is_application_open:

        messages.warning(
            request,
            "Applications for this job are closed."
        )

        return redirect("job_detail", job_id=job.id)

    errors = []

    if request.method == "POST":

        full_name = request.POST.get(
            "full_name", ""
        ).strip()

        email = request.POST.get(
            "email", ""
        ).strip()

        phone = request.POST.get(
            "phone", ""
        ).strip()

        resume = request.FILES.get("resume")

        cover_letter = request.POST.get(
            "cover_letter", ""
        ).strip()

        if not full_name:
            errors.append("Full name is required.")

        try:
            validate_email(email)
        except ValidationError:
            errors.append("Please enter a valid email address.")

        if not phone.isdigit() or not 10 <= len(phone) <= 15:
            errors.append("Enter a valid phone number.")


        if not resume:
            errors.append("Please upload your resume.")
        else:
            import os

            extension = os.path.splitext(resume.name)[1].lower()

            if extension != ".pdf":
                errors.append("Only PDF resumes are allowed.")

            elif resume.size > 5 * 1024 * 1024:
                errors.append("Resume must not exceed 5 MB.")

            else:
                try:
                    resume.seek(0)

                    if resume.read(5) != b"%PDF-":
                        errors.append("Invalid PDF file.")

                    resume.seek(0)

                    if not errors:
                        pdf = PdfReader(resume, strict=True)

                        if not pdf.pages:
                            errors.append(
                                "The uploaded PDF contains no pages."
                            )

                except Exception:
                    errors.append(
                        "Unable to read PDF. Please upload a valid PDF."
                    )

                finally:
                    resume.seek(0)
        if not errors:

            application = JobApplication.objects.create(
                user=request.user,
                job=job,
                full_name=full_name,
                email=email,
                phone=phone,
                resume=resume,
                cover_letter=cover_letter
            )

            # Candidate application confirmation
            candidate_subject = (
                f"Application Received - {job.title} | JobVista"
            )

            candidate_message = f"""
Hello {full_name},

Your job application has been successfully submitted.

Job Details:
Job Title: {job.title}
Company: {job.company}
Location: {job.location}

Application Status: Pending

You can log in to JobVista to track your application status.

Thank you for using JobVista.

Regards,
JobVista Team
"""

            send_jobvista_email(
                candidate_subject,
                candidate_message,
                email
            )

            # Recruiter new application notification
            recruiter_email = job.posted_by.email

            recruiter_subject = (
                f"New Application Received - {job.title} | JobVista"
            )

            recruiter_message = f"""
Hello {job.posted_by.username},

A new candidate has applied for your job posting.

Job Title: {job.title}

Candidate Details:
Name: {full_name}
Email: {email}
Phone: {phone}

Please log in to your JobVista Recruiter Dashboard
to review the application and resume.

Regards,
JobVista Team
"""

            send_jobvista_email(
                recruiter_subject,
                recruiter_message,
                recruiter_email
            )

            return render(
                request,
                "application_success.html",
                {
                    "application": application,
                    "job": job
                }
            )

    return render(
        request,
        "apply_job.html",
        {
            "job": job,
            "errors": errors
        }
    )


# ------------------------------------------
# RECRUITER DASHBOARD + JOB ANALYTICS
# ------------------------------------------

@recruiter_required
def recruiter_dashboard(request):

    jobs = Job.objects.filter(
        posted_by=request.user
    ).order_by("-created_at")

    total_views = 0

    for job in jobs:

        job.application_count = JobApplication.objects.filter(
            job=job
        ).count()

        job.total_views = job.views_count or 0

        if job.views_count > 0:
            job.conversion_rate = round(
                (job.application_count / job.views_count) * 100,
                2
            )
        else:
            job.conversion_rate = 0

        total_views += job.views_count or 0

    jobs_list = list(jobs)

    most_viewed_job = None
    most_applied_job = None

    if jobs_list:

        most_viewed_job = max(
            jobs_list,
            key=lambda job: job.views_count
        )

        most_applied_job = max(
            jobs_list,
            key=lambda job: job.application_count
        )

    my_job_ids = [job.id for job in jobs_list]

    applications = JobApplication.objects.filter(
        job_id__in=my_job_ids
    )

    total_applications = applications.count()

    pending_applications = applications.filter(
        status="Pending"
    ).count()

    shortlisted_applications = applications.filter(
        status="Shortlisted"
    ).count()

    selected_applications = applications.filter(
        status="Selected"
    ).count()

    rejected_applications = applications.filter(
        status="Rejected"
    ).count()

    if total_views > 0:
        overall_conversion_rate = round(
            (total_applications / total_views) * 100,
            2
        )
    else:
        overall_conversion_rate = 0

    return render(
        request,
        "recruiter_dashboard.html",
        {
            "my_jobs": jobs_list,
            "total_applications": total_applications,
            "pending_applications": pending_applications,
            "shortlisted_applications": shortlisted_applications,
            "selected_applications": selected_applications,
            "rejected_applications": rejected_applications,
            "total_views": total_views,
            "most_viewed_job": most_viewed_job,
            "most_applied_job": most_applied_job,
            "overall_conversion_rate": overall_conversion_rate,
        }
    )


# ------------------------------------------
# RECRUITER: POST JOB
# ------------------------------------------

@recruiter_required
def post_job(request):

    company = CompanyProfile.objects.filter(
        owner=request.user
    ).first()

    if not company:
        messages.warning(
            request,
            "Please create your company profile before posting a job."
        )
        return redirect("company_profile")

    if company.verification_status != "Approved":

        if company.verification_status == "Pending":
            message = (
                "Your company verification is pending. "
                "You can post jobs after admin approval."
            )

        elif company.verification_status == "Rejected":
            message = (
                "Your company verification was rejected. "
                "Please update your company details and resubmit."
            )

        else:
            message = (
                "Please submit your company details for admin verification "
                "before posting jobs."
            )

        messages.warning(request, message)
        return redirect("company_profile")

    if request.method == "POST":

        form = JobPostForm(request.POST)

        if form.is_valid():

            job = form.save(commit=False)

            job.posted_by = request.user
            job.company = company.company_name
            job.save()

            messages.success(request, "Job posted successfully!")

            return redirect("recruiter_dashboard")

    else:
        form = JobPostForm()

    return render(
        request,
        "post_job.html",
        {
            "form": form,
            "company": company
        }
    )


# ------------------------------------------
# RECRUITER: MANAGE APPLICATIONS + STATUS EMAIL
# ------------------------------------------

@recruiter_required
def recruiter_applications(request):

    my_jobs = Job.objects.filter(
        posted_by=request.user
    )

    applications = JobApplication.objects.filter(
        job__posted_by=request.user
    ).select_related(
        "job",
        "user"
    ).order_by("-applied_at")

    if request.method == "POST":

        application_id = request.POST.get("application_id")
        new_status = request.POST.get("status")

        valid_statuses = [
            "Pending",
            "Shortlisted",
            "Rejected",
            "Selected",
        ]

        if new_status in valid_statuses:

            application = get_object_or_404(
                applications,
                id=application_id
            )

            old_status = application.status

            if old_status != new_status:

                applied_job = application.job

                application.status = new_status
                application.save(update_fields=["status"])

                status_messages = {
                    "Pending": (
                        "Your application is currently under review."
                    ),
                    "Shortlisted": (
                        "Congratulations! Your application has been shortlisted."
                    ),
                    "Rejected": (
                        "Thank you for applying. Unfortunately, "
                        "your application was not selected at this stage."
                    ),
                    "Selected": (
                        "Congratulations! You have been selected for this job."
                    ),
                }

                candidate_email = (
                    application.email
                    or (
                        application.user.email
                        if application.user
                        else ""
                    )
                )

                email_subject = (
                    f"Application Status Update - "
                    f"{applied_job.title} | JobVista"
                )

                email_message = f"""
Hello {application.full_name},

There is an update regarding your job application.

Job Title: {applied_job.title}
Company: {applied_job.company}

Previous Status: {old_status}
New Status: {new_status}

{status_messages[new_status]}

Please log in to your JobVista account
to check your application details.

Regards,
JobVista Team
"""

                if candidate_email:
                    send_jobvista_email(
                        email_subject,
                        email_message,
                        candidate_email
                    )

            return redirect("recruiter_applications")

    for application in applications:
        application.applied_job = application.job

    return render(
        request,
        "recruiter_applications.html",
        {
            "applications": applications,
            "my_jobs": my_jobs,
        }
    )

# ------------------------------------------
# RECRUITER: EDIT JOB
# ------------------------------------------

@recruiter_required
def edit_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        posted_by=request.user
    )

    company = get_approved_company(request.user)

    if not company:
        messages.warning(
            request,
            "Your company must be approved before you can edit jobs."
        )
        return redirect("company_profile")

    if request.method == "POST":

        form = JobPostForm(
            request.POST,
            instance=job
        )

        if form.is_valid():

            updated_job = form.save(commit=False)

            updated_job.company = company.company_name
            updated_job.posted_by = request.user
            updated_job.save()

            messages.success(request, "Job updated successfully!")

            return redirect("recruiter_dashboard")

    else:
        form = JobPostForm(instance=job)

    return render(
        request,
        "edit_job.html",
        {
            "form": form,
            "job": job,
            "company": company
        }
    )


# ------------------------------------------
# RECRUITER: DELETE JOB
# ------------------------------------------

@recruiter_required
def delete_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        posted_by=request.user
    )

    if request.method == "POST":
        job.delete()
        messages.success(request, "Job deleted successfully.")

    return redirect("recruiter_dashboard")


# ------------------------------------------
# RECRUITER: ACTIVATE / DEACTIVATE JOB
# ------------------------------------------

@recruiter_required
def toggle_job_status(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        posted_by=request.user
    )

    if request.method == "POST":

        if job.is_active:
            job.is_active = False
            job.save(update_fields=["is_active"])
            messages.success(request, "Job deactivated successfully.")

        else:
            company = get_approved_company(request.user)

            if not company:
                messages.warning(
                    request,
                    "Your company must be approved before activating jobs."
                )
            else:
                job.company = company.company_name
                job.is_active = True
                job.save(update_fields=["company", "is_active"])

                messages.success(request, "Job activated successfully!")

    return redirect("recruiter_dashboard")



# ------------------------------------------
# CANDIDATE: MY APPLICATIONS
# ------------------------------------------

@candidate_required
def my_applications(request):

    applications = JobApplication.objects.filter(
        Q(user=request.user) |
        Q(user__isnull=True, email=request.user.email)
    ).select_related(
        "job",
        "user"
    ).order_by("-applied_at")

    for application in applications:
        application.applied_job = application.job

    return render(
        request,
        "my_applications.html",
        {"applications": applications}
    )



# ------------------------------------------
# CANDIDATE: PROFILE MANAGEMENT
# ------------------------------------------

@candidate_required
def candidate_profile(request):

    profile, created = CandidateProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST":

        form = CandidateProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Your profile has been saved successfully!"
            )

            return redirect("candidate_profile")

        else:
            messages.error(
                request,
                "Please correct the errors below."
            )

    else:
        form = CandidateProfileForm(instance=profile)

    profile_fields = [
        profile.phone,
        profile.education,
        profile.skills,
        profile.experience,
        profile.resume,
    ]

    completed_fields = sum(
        1 for field in profile_fields if field
    )

    profile_completion = int(
        (completed_fields / len(profile_fields)) * 100
    )

    return render(
        request,
        "candidate_profile.html",
        {
            "form": form,
            "profile": profile,
            "profile_completion": profile_completion,
            "completed_fields": completed_fields,
        }
    )

# ------------------------------------------
# SECURE RESUME ACCESS
# ------------------------------------------

@login_required
def application_resume(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related("job", "user"),
        id=application_id
    )

    is_admin = request.user.is_staff or request.user.is_superuser

    is_candidate = application.user_id == request.user.id

    is_recruiter = (
        application.job is not None
        and application.job.posted_by_id == request.user.id
    )

    if not (is_admin or is_candidate or is_recruiter):
        raise Http404("Resume not found.")

    if not application.resume:
        raise Http404("Resume not found.")

    try:
        resume_file = application.resume.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Resume file not found.")

    filename = application.resume.name.rsplit("/", 1)[-1]

    return FileResponse(
        resume_file,
        content_type="application/pdf",
        as_attachment=False,
        filename=filename
    )


@login_required
def candidate_resume(request, profile_id):

    profile = get_object_or_404(
        CandidateProfile,
        id=profile_id
    )

    is_admin = request.user.is_staff or request.user.is_superuser
    is_owner = profile.user_id == request.user.id

    if not (is_admin or is_owner):
        raise Http404("Resume not found.")

    if not profile.resume:
        raise Http404("Resume not found.")

    try:
        resume_file = profile.resume.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Resume file not found.")

    filename = profile.resume.name.rsplit("/", 1)[-1]

    return FileResponse(
        resume_file,
        content_type="application/pdf",
        as_attachment=False,
        filename=filename
    )
