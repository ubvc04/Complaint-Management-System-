from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Main admin dashboard
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/analytics/', views.admin_analytics, name='admin_analytics'),
    path('admin/tickets/', views.admin_tickets, name='admin_tickets'),
    path('admin/notifications/', views.notifications_view, name='admin_notifications'),
    
    # Drill-down views for dashboard statistics
    path('admin/users/', views.drill_down_users, name='drill_down_users'),
    path('admin/new-complaints/', views.drill_down_new_complaints, name='drill_down_new_complaints'),
    path('admin/pending-complaints/', views.drill_down_pending_complaints, name='drill_down_pending_complaints'),
    path('admin/resolved-complaints/', views.drill_down_resolved_complaints, name='drill_down_resolved_complaints'),
    
    # Admin API endpoints
    path('admin/assign-ticket/<int:complaint_id>/', views.assign_ticket, name='assign_ticket'),
    path('admin/respond/<int:complaint_id>/', views.respond_to_complaint, name='respond_to_complaint'),
    path('admin/ai-suggestions/<int:complaint_id>/', views.ai_suggestions, name='ai_suggestions'),
    path('admin/export-analytics/', views.export_analytics, name='export_analytics'),
]
