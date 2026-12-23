
from django.urls import path
from . import views


urlpatterns = [
    path(
        "signup/",
        views.signup,
        name="signup"
    ),

    path(
        "verify-email/",
        views.verify_email,
        name="verify_email"
    ),

    path(
        "resend-otp/",
        views.resend_otp,
        name="resend_otp"
    ),

    path(
        "login/",
        views.user_login,
        name="login"
    ),

    path(
        "logout/",
        views.user_logout,
        name="logout"
    ),

    path(
        "role-redirect/",
        views.role_redirect,
        name="role_redirect"
    ),
]
