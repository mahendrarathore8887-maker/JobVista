from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from jobs.models import Job
from .models import CompanyProfile
from .forms import CompanyProfileForm

from accounts.decorators import recruiter_required


@recruiter_required
def company_profile(request):
    profile = CompanyProfile.objects.filter(
        owner=request.user
    ).first()

    if request.method == "POST":
        form = CompanyProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():
            company = form.save(commit=False)
            company.owner = request.user

            company.verification_status = "Pending"
            company.verification_submitted_at = timezone.now()

            company.reviewed_at = None
            company.admin_notes = ""

            company.save()

            messages.success(
                request,
                "Company details submitted successfully! "
                "Your profile is now pending admin verification."
            )

            return redirect("company_profile")

        messages.error(
            request,
            "Please correct the errors below."
        )

    else:
        form = CompanyProfileForm(instance=profile)

    return render(
        request,
        "companies/company_profile.html",
        {
            "form": form,
            "profile": profile,
        }
    )


def company_list(request):
    companies = CompanyProfile.objects.filter(
        verification_status="Approved"
    ).order_by("company_name")

    return render(
        request,
        "companies/company_list.html",
        {
            "companies": companies,
        }
    )


def company_detail(request, company_id):
    company = get_object_or_404(
        CompanyProfile,
        id=company_id,
        verification_status="Approved"
    )

    # Only show active jobs posted by this company's actual owner.
    company_jobs = Job.objects.filter(
        posted_by=company.owner,
        company__iexact=company.company_name,
        is_active=True
    ).order_by("-created_at")

    return render(
        request,
        "companies/company_detail.html",
        {
            "company": company,
            "company_jobs": company_jobs,
        }
    )
