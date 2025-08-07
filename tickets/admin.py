from django.contrib import admin
from .models import Complaint, Ticket, ComplaintUpdate, ComplaintResponse

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'title', 'user', 'category', 'priority', 'status', 'created_at')
    list_filter = ('status', 'category', 'priority', 'created_at')
    search_fields = ('reference_number', 'title', 'message', 'user__username', 'user__email')
    readonly_fields = ('reference_number', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'message', 'reference_number')
        }),
        ('Classification', {
            'fields': ('category', 'priority', 'status')
        }),
        ('AI Predictions', {
            'fields': ('predicted_category', 'predicted_priority'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
        ('Attachments', {
            'fields': ('attachments',),
            'classes': ('collapse',)
        }),
    )

@admin.register(ComplaintResponse)
class ComplaintResponseAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'admin', 'created_at', 'is_public')
    list_filter = ('is_public', 'created_at')
    search_fields = ('complaint__reference_number', 'admin__username', 'message')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'assigned_agent', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('complaint__reference_number', 'assigned_agent__username')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ComplaintUpdate)
class ComplaintUpdateAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('complaint__reference_number', 'message')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
