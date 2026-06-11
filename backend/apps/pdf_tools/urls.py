from django.urls import path
from .views import (
    MergePDFView, SplitPDFView, CompressPDFView,
    RotatePDFView, WatermarkPDFView, EncryptPDFView,
    DecryptPDFView, RedactPDFView, AddTextPDFView,
    ExtractTextView, ExtractImagesView, OCRPDFView,
    ConvertPDFView, WordToPDFView, ImagesToPDFView,
)

urlpatterns = [
    # Organize
    path('merge/', MergePDFView.as_view()),
    path('<uuid:pk>/split/', SplitPDFView.as_view()),
    path('<uuid:pk>/compress/', CompressPDFView.as_view()),
    path('<uuid:pk>/rotate/', RotatePDFView.as_view()),

    # Edit
    path('<uuid:pk>/watermark/', WatermarkPDFView.as_view()),
    path('<uuid:pk>/add-text/', AddTextPDFView.as_view()),
    path('<uuid:pk>/redact/', RedactPDFView.as_view()),

    # Security
    path('<uuid:pk>/encrypt/', EncryptPDFView.as_view()),
    path('<uuid:pk>/decrypt/', DecryptPDFView.as_view()),

    # Extract
    path('<uuid:pk>/extract-text/', ExtractTextView.as_view()),
    path('<uuid:pk>/extract-images/', ExtractImagesView.as_view()),

    # OCR
    path('<uuid:pk>/ocr/', OCRPDFView.as_view()),

    # Convert FROM pdf
    path('<uuid:pk>/convert/', ConvertPDFView.as_view()),

    # Convert TO pdf
    path('word-to-pdf/', WordToPDFView.as_view()),
    path('images-to-pdf/', ImagesToPDFView.as_view()),
]
