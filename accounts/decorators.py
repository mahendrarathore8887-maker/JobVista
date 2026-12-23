
from functools import wraps

from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required

from .views import user_has_role


def role_required(role):
    """
    Restrict a view to users having a specified role.
    """

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            if user_has_role(request.user, role):
                return view_func(request, *args, **kwargs)

            return redirect("home")

        return wrapper

    return decorator


def candidate_required(view_func):
    """
    Only Candidate users can access candidate-only pages.
    Recruiters are not allowed, even if they also have Candidate role.
    """

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if user_has_role(request.user, "Recruiter"):
            return redirect("home")

        if user_has_role(request.user, "Candidate"):
            return view_func(request, *args, **kwargs)

        return redirect("home")

    return wrapper


def recruiter_required(view_func):
    return role_required("Recruiter")(view_func)
