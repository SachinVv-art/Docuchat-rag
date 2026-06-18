"""Documents URL configuration."""
from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('', views.DocumentListView.as_view(), name='list'),
    path('upload/', views.DocumentUploadView.as_view(), name='upload'),
    path('<uuid:pk>/', views.DocumentDetailView.as_view(), name='detail'),
    path('<uuid:pk>/retry/', views.DocumentRetryView.as_view(), name='retry'),
]
