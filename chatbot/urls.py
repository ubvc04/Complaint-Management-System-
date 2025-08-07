from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    # Main chatbot interface
    path('', views.chatbot_view, name='chatbot'),
    
    # Chatbot API endpoints
    path('api/message/', views.chatbot_message, name='chatbot_message'),
    path('api/submit-complaint/', views.submit_complaint_via_chatbot, name='submit_complaint'),
    path('api/complaint-status/<int:complaint_id>/', views.get_complaint_status, name='complaint_status'),
    path('api/user-complaints/', views.get_user_complaints, name='user_complaints'),
    path('api/feedback/<int:complaint_id>/', views.chatbot_feedback, name='chatbot_feedback'),
    path('api/analytics/', views.chatbot_analytics, name='chatbot_analytics'),
    path('api/help/', views.chatbot_help, name='chatbot_help'),
    path('api/model-status/', views.model_status, name='model_status'),
]
