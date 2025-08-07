from django.urls import path
from . import views

app_name = 'tickets'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('complaints/', views.complaint_list_view, name='complaint_list'),
    path('admin/complaints/', views.admin_complaint_list_view, name='admin_complaint_list'),
    path('complaints/create/', views.complaint_create_view, name='complaint_create'),
    path('complaints/<int:complaint_id>/', views.complaint_detail_view, name='complaint_detail'),
    path('complaints/<int:complaint_id>/delete/', views.complaint_delete_view, name='complaint_delete'),
    path('admin/complaints/<int:complaint_id>/', views.admin_complaint_detail_view, name='admin_complaint_detail'),
    path('complaints/<int:complaint_id>/respond/', views.admin_response_view, name='admin_response'),
    path('complaints/status/', views.complaint_status_view, name='complaint_status'),
    path('complaints/status/<str:reference_number>/', views.complaint_status_api, name='complaint_status_api'),
    path('tickets/<int:ticket_id>/update/', views.ticket_update_view, name='ticket_update'),
    path('webhook/chatbot/', views.chatbot_webhook, name='chatbot_webhook'),
    path('complaints/<int:complaint_id>/ai-feedback/', views.ai_feedback_view, name='ai_feedback'),
    path('test-email/', views.send_test_email_view, name='test_email'),
]
