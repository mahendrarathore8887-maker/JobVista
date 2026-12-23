
import secrets
from datetime import timedelta

from django.shortcuts import redirect, render
from django.contrib.auth import (
    login,
    logout,
    authenticate,
    get_user_model,
)
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password, check_password

from .models import UserRole, EmailVerification
from .forms import SignupForm


User = get_user_model()

OTP_EXPIRY_MINUTES = 5
MAX_OTP_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 60


def assign_role(user, role):
    if role not in ["Candidate", "Recruiter"]:
        return False

    UserRole.objects.get_or_create(
        user=user,
        role=role
    )
    return True


def user_has_role(user, role):
    if not user.is_authenticated:
        return False

    return UserRole.objects.filter(
        user=user,
        role=role
    ).exists()


def generate_otp():
    return f"{secrets.randbelow(900000) + 100000}"


def send_verification_otp(user):
    otp = generate_otp()

    send_mail(
        subject="JobVista Email Verification OTP",
        message=(
            f"Your JobVista verification OTP is {otp}.\n\n"
            f"This OTP expires in {OTP_EXPIRY_MINUTES} minutes.\n"
            "Do not share this OTP with anyone."
        ),
        from_email=None,
        recipient_list=[user.email],
        fail_silently=False,
    )

    EmailVerification.objects.update_or_create(
        user=user,
        defaults={
            "otp_hash": make_password(otp),
            "expires_at": timezone.now() + timedelta(
                minutes=OTP_EXPIRY_MINUTES
            ),
            "attempts": 0,
            "is_verified": False,
        }
    )


def signup(request):
    if request.user.is_authenticated:
        return redirect("role_redirect")

    if request.method == "POST":
        form = SignupForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            role = form.cleaned_data["role"]

            request.session["pending_signup_role"] = role
            request.session["pending_signup_user_id"] = user.id

            try:
                send_verification_otp(user)

            except Exception:
                user.delete()

                request.session.pop(
                    "pending_signup_user_id",
                    None
                )
                request.session.pop(
                    "pending_signup_role",
                    None
                )

                messages.error(
                    request,
                    "OTP could not be sent. Please try again."
                )

                return render(
                    request,
                    "accounts/signup.html",
                    {"form": form}
                )

            request.session["otp_last_sent"] = (
                timezone.now().timestamp()
            )

            messages.success(
                request,
                "OTP sent successfully. Please verify your email."
            )

            return redirect("verify_email")

    else:
        form = SignupForm()

    return render(
        request,
        "accounts/signup.html",
        {"form": form}
    )


def verify_email(request):
    pending_user_id = request.session.get(
        "pending_signup_user_id"
    )

    if not pending_user_id:
        messages.error(request, "Please register first.")
        return redirect("signup")

    user = User.objects.filter(
        id=pending_user_id,
        is_active=False
    ).first()

    if not user:
        request.session.pop("pending_signup_user_id", None)
        request.session.pop("pending_signup_role", None)

        messages.error(
            request,
            "Registration session expired. Please register again."
        )
        return redirect("signup")

    verification = EmailVerification.objects.filter(
        user=user
    ).first()

    if not verification:
        messages.error(
            request,
            "Verification record not found. Please register again."
        )
        return redirect("signup")

    if request.method == "POST":
        otp = request.POST.get("otp", "").strip()

        if verification.is_verified:
            messages.info(request, "Email is already verified.")
            return redirect("login")

        if timezone.now() >= verification.expires_at:
            messages.error(
                request,
                "OTP has expired. Please resend OTP."
            )

        elif verification.attempts >= MAX_OTP_ATTEMPTS:
            messages.error(
                request,
                "Maximum attempts reached. Please resend OTP."
            )

        else:
            verification.attempts += 1
            verification.save(update_fields=["attempts"])

            if (
                len(otp) == 6
                and otp.isdigit()
                and check_password(otp, verification.otp_hash)
            ):
                verification.is_verified = True
                verification.save(update_fields=["is_verified"])

                user.is_active = True
                user.save(update_fields=["is_active"])

                role = request.session.get(
                    "pending_signup_role"
                )
                assign_role(user, role)

                request.session.pop(
                    "pending_signup_user_id",
                    None
                )
                request.session.pop(
                    "pending_signup_role",
                    None
                )
                request.session.pop("otp_last_sent", None)

                login(
                    request,
                    user,
                    backend="django.contrib.auth.backends.ModelBackend"
                )

                messages.success(
                    request,
                    "Email verified successfully. Welcome to JobVista!"
                )
                return redirect("role_redirect")

            messages.error(
                request,
                "Invalid OTP. Please try again."
            )

    return render(
        request,
        "accounts/verify_email.html",
        {"email": user.email}
    )


@require_POST
def resend_otp(request):
    pending_user_id = request.session.get(
        "pending_signup_user_id"
    )

    if not pending_user_id:
        messages.error(request, "Please register first.")
        return redirect("signup")

    user = User.objects.filter(
        id=pending_user_id,
        is_active=False
    ).first()

    if not user:
        messages.error(
            request,
            "Registration session expired. Please register again."
        )
        return redirect("signup")

    verification = EmailVerification.objects.filter(
        user=user,
        is_verified=False
    ).first()

    if not verification:
        messages.error(
            request,
            "Verification record not found."
        )
        return redirect("signup")

    last_sent = request.session.get("otp_last_sent")

    if last_sent:
        elapsed = timezone.now().timestamp() - float(last_sent)

        if elapsed < OTP_RESEND_COOLDOWN_SECONDS:
            remaining = int(
                OTP_RESEND_COOLDOWN_SECONDS - elapsed
            ) + 1

            messages.error(
                request,
                f"Please wait {remaining} seconds before requesting another OTP."
            )
            return redirect("verify_email")

    try:
        send_verification_otp(user)

    except Exception:
        messages.error(
            request,
            "Unable to resend OTP. Please try again later."
        )
        return redirect("verify_email")

    request.session["otp_last_sent"] = (
        timezone.now().timestamp()
    )

    messages.success(
        request,
        "A new OTP has been sent to your email."
    )
    return redirect("verify_email")


@login_required
@require_POST
def user_logout(request):
    logout(request)

    messages.success(
        request,
        "You have been logged out successfully."
    )
    return redirect("home")


def user_login(request):
    if request.user.is_authenticated:
        return redirect("role_redirect")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("role_redirect")

        messages.error(
            request,
            "Invalid username or password."
        )

    return render(request, "accounts/login.html")


@login_required
def role_redirect(request):
    if user_has_role(request.user, "Recruiter"):
        return redirect("recruiter_dashboard")

    if user_has_role(request.user, "Candidate"):
        return redirect("my_applications")

    return redirect("home")
