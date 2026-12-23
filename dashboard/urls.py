from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('career-advice/', views.career_advice, name='career_advice'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
]
