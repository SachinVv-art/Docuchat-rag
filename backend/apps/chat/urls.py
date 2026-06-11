"""Chat URL configuration."""
from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('sessions/', views.ChatSessionListView.as_view(), name='session-list'),
    path('sessions/<uuid:pk>/', views.ChatSessionDetailView.as_view(), name='session-detail'),
    path('<uuid:document_id>/stream/', views.ChatStreamView.as_view(), name='stream'),
]
