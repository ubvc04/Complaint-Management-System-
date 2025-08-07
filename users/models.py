from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model for the complaint management system."""
    
    USER_TYPE_CHOICES = [
        ('customer', 'Customer'),
        ('agent', 'Agent'),
        ('admin', 'Administrator'),
    ]
    
    user_type = models.CharField(
        max_length=10,
        choices=USER_TYPE_CHOICES,
        default='customer'
    )
    
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    
    # Agent-specific fields
    department = models.CharField(max_length=100, blank=True, null=True)
    specialization = models.CharField(max_length=100, blank=True, null=True)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"
    
    @property
    def is_agent(self):
        return self.user_type == 'agent' or self.is_staff
    
    @property
    def is_customer(self):
        return self.user_type == 'customer'
    
    @property
    def is_admin(self):
        """Check if user is an admin (superuser or admin type)"""
        return self.is_superuser or self.user_type == 'admin' or self.is_staff
    
    @property
    def can_create_tickets(self):
        """Only customers can create tickets"""
        return self.is_customer
    
    @property
    def can_manage_tickets(self):
        """Admins and agents can manage tickets"""
        return self.is_admin or self.is_agent
    
    def get_display_name(self):
        """Get user's display name"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
