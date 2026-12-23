
from django import forms
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError
from io import BytesIO

from .models import CompanyProfile


class CompanyProfileForm(forms.ModelForm):

    MAX_LOGO_SIZE = 2 * 1024 * 1024
    MAX_DOCUMENT_SIZE = 5 * 1024 * 1024

    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
    DOCUMENT_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

    class Meta:
        model = CompanyProfile

        fields = [
            "company_name",
            "tagline",
            "website",
            "email",
            "phone",
            "industry",
            "location",
            "description",
            "logo",
            "registered_address",
            "gstin",
            "cin",
            "verification_document",
        ]

        widgets = {
            "company_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter company name",
            }),
            "tagline": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Short company tagline",
            }),
            "website": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://example.com",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "company@example.com",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Company contact number",
            }),
            "industry": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. IT, Finance, Healthcare",
            }),
            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Company location",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Describe your company",
            }),
            "logo": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".jpg,.jpeg,.png,.webp",
            }),
            "registered_address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Complete registered company address",
            }),
            "gstin": forms.TextInput(attrs={
                "class": "form-control",
                "maxlength": 15,
                "placeholder": "Enter 15-character GSTIN",
            }),
            "cin": forms.TextInput(attrs={
                "class": "form-control",
                "maxlength": 21,
                "placeholder": "Enter 21-character CIN (if applicable)",
            }),
            "verification_document": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf,.jpg,.jpeg,.png",
            }),
        }

    def clean_company_name(self):
        company_name = self.cleaned_data["company_name"].strip()

        if not company_name:
            raise forms.ValidationError("Company name is required.")

        return company_name

    def clean_gstin(self):
        gstin = self.cleaned_data.get("gstin", "").strip().upper()

        if gstin and len(gstin) != 15:
            raise forms.ValidationError(
                "GSTIN must contain exactly 15 characters."
            )

        return gstin

    def clean_cin(self):
        cin = self.cleaned_data.get("cin", "").strip().upper()

        if cin and len(cin) != 21:
            raise forms.ValidationError(
                "CIN must contain exactly 21 characters."
            )

        return cin

    def _validate_image(self, uploaded_file, allowed_extensions, max_size):
        if not uploaded_file:
            return uploaded_file

        import os

        extension = os.path.splitext(uploaded_file.name)[1].lower()

        if extension not in allowed_extensions:
            raise ValidationError(
                "Invalid image format. Allowed formats: JPG, JPEG, PNG, WEBP."
            )

        if uploaded_file.size > max_size:
            raise ValidationError(
                "Image size must not exceed 2 MB."
            )

        try:
            uploaded_file.seek(0)
            image = Image.open(uploaded_file)
            image.verify()
            uploaded_file.seek(0)

            image = Image.open(uploaded_file)
            image_format = image.format
            image.verify()

            allowed_formats = {
                "JPEG", "PNG", "WEBP"
            }

            if image_format not in allowed_formats:
                raise ValidationError("Unsupported image format.")

        except (UnidentifiedImageError, OSError, ValueError):
            raise ValidationError(
                "Please upload a valid image file."
            )

        finally:
            uploaded_file.seek(0)

        return uploaded_file

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")

        if not logo or not hasattr(logo, "size"):
            return logo

        return self._validate_image(
            logo,
            self.IMAGE_EXTENSIONS,
            self.MAX_LOGO_SIZE
        )

    def clean_verification_document(self):
        document = self.cleaned_data.get("verification_document")

        if not document or not hasattr(document, "size"):
            return document

        import os

        extension = os.path.splitext(document.name)[1].lower()

        if extension not in self.DOCUMENT_EXTENSIONS:
            raise ValidationError(
                "Only PDF, JPG, JPEG and PNG documents are allowed."
            )

        if document.size > self.MAX_DOCUMENT_SIZE:
            raise ValidationError(
                "Verification document must not exceed 5 MB."
            )

        document.seek(0)
        file_header = document.read(8)
        document.seek(0)

        if extension == ".pdf":
            if not file_header.startswith(b"%PDF-"):
                raise ValidationError("Invalid PDF document.")

        else:
            self._validate_image(
                document,
                {extension},
                self.MAX_DOCUMENT_SIZE
            )

        return document
