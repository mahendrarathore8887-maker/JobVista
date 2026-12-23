
import os

from django import forms
from django.utils import timezone

from .models import Job, CandidateProfile


class JobPostForm(forms.ModelForm):

    class Meta:
        model = Job

        fields = [
            "title",
            "location",
            "salary",
            "experience",
            "job_type",
            "work_mode",
            "description",
            "responsibilities",
            "skills",
            "qualification",
            "application_deadline",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Job Title"
            }),
            "location": forms.TextInput(attrs={
                "placeholder": "Job Location"
            }),
            "salary": forms.TextInput(attrs={
                "placeholder": "Example: ₹5–10 LPA"
            }),
            "experience": forms.TextInput(attrs={
                "placeholder": "Example: 1–3 Years"
            }),
            "application_deadline": forms.DateInput(attrs={
                "type": "date",
                "min": timezone.localdate().isoformat()
            }),
            "description": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Write job description..."
            }),
            "responsibilities": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Enter key responsibilities..."
            }),
            "skills": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Enter required skills..."
            }),
            "qualification": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Enter required qualifications..."
            }),
        }

    def clean_application_deadline(self):
        deadline = self.cleaned_data.get("application_deadline")

        if deadline and deadline < timezone.localdate():
            raise forms.ValidationError(
                "Application deadline cannot be in the past."
            )

        return deadline


class CandidateProfileForm(forms.ModelForm):

    MAX_RESUME_SIZE = 5 * 1024 * 1024

    class Meta:
        model = CandidateProfile

        fields = [
            "phone",
            "education",
            "skills",
            "experience",
            "resume",
        ]

        widgets = {
            "phone": forms.TextInput(attrs={
                "placeholder": "Enter 10-digit phone number",
                "maxlength": "10",
                "minlength": "10",
                "pattern": "[0-9]{10}",
                "inputmode": "numeric",
                "autocomplete": "tel",
            }),
            "education": forms.TextInput(attrs={
                "placeholder": "Enter your education"
            }),
            "skills": forms.Textarea(attrs={
                "placeholder": "Enter your skills",
                "rows": 4
            }),
            "experience": forms.TextInput(attrs={
                "placeholder": "Enter your experience"
            }),
            "resume": forms.ClearableFileInput(attrs={
                "accept": ".pdf",
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()

        if not phone.isdigit():
            raise forms.ValidationError(
                "Phone number must contain digits only."
            )

        if len(phone) != 10:
            raise forms.ValidationError(
                "Phone number must contain exactly 10 digits."
            )

        return phone

    def clean_resume(self):
        resume = self.cleaned_data.get("resume")

        # No new upload or existing file retained.
        if not resume or not hasattr(resume, "size"):
            return resume

        extension = os.path.splitext(resume.name)[1].lower()

        if extension != ".pdf":
            raise forms.ValidationError(
                "Only PDF resume files are allowed."
            )

        if resume.size > self.MAX_RESUME_SIZE:
            raise forms.ValidationError(
                "Resume file size must not exceed 5 MB."
            )

        try:
            resume.seek(0)
            header = resume.read(5)
            resume.seek(0)

            if header != b"%PDF-":
                raise forms.ValidationError(
                    "Invalid PDF file. Please upload a genuine PDF document."
                )

            # Check PDF structure and readability.
            from pypdf import PdfReader

            reader = PdfReader(resume, strict=True)

            if not reader.pages:
                raise forms.ValidationError(
                    "The uploaded PDF does not contain any pages."
                )

        except forms.ValidationError:
            raise

        except Exception:
            raise forms.ValidationError(
                "Unable to read this PDF. Please upload a valid PDF document."
            )

        finally:
            resume.seek(0)

        return resume
