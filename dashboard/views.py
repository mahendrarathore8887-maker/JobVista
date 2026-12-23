
from django.shortcuts import render


def home(request):
    return render(request, 'home.html')


def career_advice(request):
    return render(request, 'career_advice.html')


def about(request):
    return render(request, 'about.html')


def contact(request):
    return render(request, 'contact.html')
