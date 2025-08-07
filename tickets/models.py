from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
import uuid

User = get_user_model()

class Complaint(models.Model):
    STATUS_CHOICES = [
        ('registered', 'Registered'),
        ('in_progress', 'In Progress'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('escalated', 'Escalated'),
        ('closed', 'Closed'),
        ('reopened', 'Reopened'),  # New status for reopened tickets
        ('ai_processing', 'AI Processing'),  # AI is analyzing the complaint
        ('ai_resolved', 'Resolved by Bot'),  # AI successfully resolved the issue
        ('pending_admin_review', 'Pending Admin Review'),  # User rejected AI solution or AI not confident
        ('resolved_by_bot', 'Resolved by Bot'),  # New status for bot resolution
        ('pending_admin', 'Pending Admin'),  # New status for admin escalation
    ]
    
    PRIORITY_CHOICES = [
        ('urgent', 'Urgent'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]
    
    CATEGORY_CHOICES = [
        ('billing', 'Billing'),
        ('service', 'Service'),
        ('technical', 'Technical'),
        ('general', 'General'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints')
    title = models.CharField(max_length=200)
    message = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered')
    reference_number = models.CharField(max_length=20, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    attachments = models.FileField(upload_to='complaints/', blank=True, null=True)
    
    # AI prediction fields
    predicted_category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, blank=True, null=True)
    predicted_priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, blank=True, null=True)
    
    # AI Assistant fields
    ai_response = models.TextField(blank=True, null=True)  # AI's proposed solution
    ai_confidence = models.FloatField(blank=True, null=True)  # AI's confidence level (0-1)
    ai_processed_at = models.DateTimeField(blank=True, null=True)  # When AI processed the complaint
    user_satisfied_with_ai = models.BooleanField(blank=True, null=True)  # User feedback on AI solution
    user_feedback_at = models.DateTimeField(blank=True, null=True)  # When user provided feedback
    
    # New Gemini Integration fields
    resolved_by_bot = models.BooleanField(default=False)  # Whether bot resolved the issue
    bot_confidence = models.FloatField(blank=True, null=True)  # Bot's confidence level (0-1)
    escalated_to_admin = models.BooleanField(default=False)  # Whether escalated to admin
    user_satisfied = models.BooleanField(blank=True, null=True)  # User satisfaction with bot response
    
    # SLA tracking
    sla_deadline = models.DateTimeField(blank=True, null=True)
    sla_breached = models.BooleanField(default=False)
    sla_breach_time = models.DateTimeField(blank=True, null=True)
    
    # Resolution tracking
    resolved_at = models.DateTimeField(blank=True, null=True)
    resolution_time = models.DurationField(blank=True, null=True)
    
    # Admin response tracking
    admin_response = models.TextField(blank=True, null=True)
    responded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='responded_complaints')
    responded_at = models.DateTimeField(blank=True, null=True)
    
    # Reopening tracking
    reopened_count = models.PositiveIntegerField(default=0)
    last_reopened_at = models.DateTimeField(blank=True, null=True)
    
    # Escalation tracking
    escalation_flag = models.BooleanField(default=False)  # Whether escalated
    escalated_at = models.DateTimeField(blank=True, null=True)  # When escalated
    escalation_reason = models.TextField(blank=True, null=True)  # Reason for escalation
    
    # Bot resolution tracking
    is_solved_by_bot = models.BooleanField(default=False)  # Whether solved by bot
    bot_solution_provided = models.BooleanField(default=False)  # Whether bot provided solution
    
    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"COMP-{uuid.uuid4().hex[:8].upper()}"
        
        # Calculate SLA deadline based on priority
        if not self.sla_deadline:
            self.calculate_sla_deadline()
        
        # Check for SLA breach
        self.check_sla_breach()
        
        # Calculate resolution time when status changes to resolved
        if self.status in ['resolved', 'resolved_by_bot'] and not self.resolved_at:
            self.resolved_at = timezone.now()
            if self.created_at:
                self.resolution_time = self.resolved_at - self.created_at
        
        # Track reopening
        if self.status == 'reopened' and not self.last_reopened_at:
            self.reopened_count += 1
            self.last_reopened_at = timezone.now()
        
        super().save(*args, **kwargs)
    
    def calculate_sla_deadline(self):
        """Calculate SLA deadline based on priority."""
        if not self.created_at:
            return
        
        sla_hours = {
            'urgent': 1,    # 1 hour
            'high': 4,      # 4 hours
            'medium': 8,    # 8 hours
            'low': 24,      # 24 hours
        }
        
        hours = sla_hours.get(self.priority, 8)
        self.sla_deadline = self.created_at + timedelta(hours=hours)
    
    def check_sla_breach(self):
        """Check if SLA has been breached."""
        if self.sla_deadline and timezone.now() > self.sla_deadline and not self.sla_breached:
            self.sla_breached = True
            self.sla_breach_time = timezone.now()
    
    def get_sla_status(self):
        """Get SLA status."""
        if self.sla_breached:
            return 'breached'
        elif self.sla_deadline:
            if timezone.now() > self.sla_deadline:
                return 'breached'
            else:
                return 'active'
        return 'not_set'
    
    def get_time_remaining(self):
        """Get time remaining until SLA breach."""
        if self.sla_deadline and not self.sla_breached:
            remaining = self.sla_deadline - timezone.now()
            return max(remaining, timedelta(0))
        return timedelta(0)
    
    def escalate(self):
        """Escalate the complaint."""
        self.status = 'escalated'
        self.escalation_flag = True
        self.escalated_at = timezone.now()
        self.save()
    
    def resolve(self, admin_user, response_text):
        """Resolve the complaint with admin response."""
        self.status = 'resolved'
        self.resolved_at = timezone.now()
        self.responded_by = admin_user
        self.admin_response = response_text
        self.responded_at = timezone.now()
        if self.created_at:
            self.resolution_time = self.resolved_at - self.created_at
        self.save()
    
    def reopen(self):
        """Reopen the complaint."""
        self.status = 'reopened'
        self.reopened_count += 1
        self.last_reopened_at = timezone.now()
        self.save()
    
    def is_reopenable(self):
        """Check if complaint can be reopened."""
        return self.status in ['resolved', 'closed'] and self.reopened_count < 3
    
    def process_with_ai(self, ai_response, confidence):
        """Process complaint with AI response."""
        self.ai_response = ai_response
        self.ai_confidence = confidence
        self.ai_processed_at = timezone.now()
        self.bot_solution_provided = True
        self.save()
    
    def ai_resolve(self):
        """Mark as resolved by AI."""
        self.status = 'resolved_by_bot'
        self.resolved_by_bot = True
        self.is_solved_by_bot = True
        self.resolved_at = timezone.now()
        if self.created_at:
            self.resolution_time = self.resolved_at - self.created_at
        self.save()
    
    def forward_to_admin(self):
        """Forward complaint to admin."""
        self.status = 'pending_admin'
        self.escalated_to_admin = True
        self.escalation_flag = True
        self.escalated_at = timezone.now()
        self.save()
    
    def user_feedback_on_ai(self, is_satisfied):
        """Record user feedback on AI solution."""
        self.user_satisfied = is_satisfied
        self.user_feedback_at = timezone.now()
        
        if is_satisfied:
            self.ai_resolve()
        else:
            self.forward_to_admin()
        
        self.save()
    
    def is_ai_processed(self):
        """Check if complaint has been processed by AI."""
        return self.ai_processed_at is not None
    
    def is_ai_resolved(self):
        """Check if complaint was resolved by AI."""
        return self.status == 'resolved_by_bot' and self.resolved_by_bot
    
    def is_pending_admin_review(self):
        """Check if complaint is pending admin review."""
        return self.status == 'pending_admin' and self.escalated_to_admin
    
    def __str__(self):
        return f"{self.reference_number} - {self.title}"
    
    class Meta:
        ordering = ['-created_at']

class Ticket(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('escalated', 'Escalated'),
        ('closed', 'Closed'),
    ]
    
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='ticket')
    assigned_agent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    category = models.CharField(max_length=20, choices=Complaint.CATEGORY_CHOICES)
    priority = models.CharField(max_length=20, choices=Complaint.PRIORITY_CHOICES)
    
    # SLA tracking
    sla_deadline = models.DateTimeField(blank=True, null=True)
    sla_breached = models.BooleanField(default=False)
    sla_breach_time = models.DateTimeField(blank=True, null=True)
    
    # Assignment tracking
    assigned_at = models.DateTimeField(blank=True, null=True)
    first_response_at = models.DateTimeField(blank=True, null=True)
    
    # Resolution tracking
    resolved_at = models.DateTimeField(blank=True, null=True)
    resolution_time = models.DurationField(blank=True, null=True)
    
    # Bot resolution tracking
    resolved_by_bot = models.BooleanField(default=False)
    resolved_by_human = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        # Set category and priority from complaint
        if not self.category:
            self.category = self.complaint.category
        if not self.priority:
            self.priority = self.complaint.priority
        
        # Calculate SLA deadline based on priority
        if not self.sla_deadline:
            self.calculate_sla_deadline()
        
        # Check for SLA breach
        self.check_sla_breach()
        
        # Update resolution tracking
        if self.status == 'resolved' and not self.resolved_at:
            self.resolved_at = timezone.now()
            if self.created_at:
                self.resolution_time = self.resolved_at - self.created_at
            
            # Track who resolved it
            if self.complaint.resolved_by_bot:
                self.resolved_by_bot = True
            else:
                self.resolved_by_human = True
        
        super().save(*args, **kwargs)
    
    def calculate_sla_deadline(self):
        """Calculate SLA deadline based on priority."""
        if not self.created_at:
            return
        
        sla_hours = {
            'urgent': 1,    # 1 hour
            'high': 4,      # 4 hours
            'medium': 8,    # 8 hours
            'low': 24,      # 24 hours
        }
        
        hours = sla_hours.get(self.priority, 8)
        self.sla_deadline = self.created_at + timedelta(hours=hours)
    
    def check_sla_breach(self):
        """Check if SLA has been breached."""
        if self.sla_deadline and timezone.now() > self.sla_deadline and not self.sla_breached:
            self.sla_breached = True
            self.sla_breach_time = timezone.now()
    
    def get_sla_status(self):
        """Get SLA status."""
        if self.sla_breached:
            return 'breached'
        elif self.sla_deadline:
            if timezone.now() > self.sla_deadline:
                return 'breached'
            else:
                return 'active'
        return 'not_set'
    
    def get_time_remaining(self):
        """Get time remaining until SLA breach."""
        if self.sla_deadline and not self.sla_breached:
            remaining = self.sla_deadline - timezone.now()
            return max(remaining, timedelta(0))
        return timedelta(0)
    
    def __str__(self):
        return f"Ticket-{self.complaint.reference_number}"
    
    class Meta:
        ordering = ['-created_at']

class ComplaintResponse(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='responses')
    admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_responses')
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_public = models.BooleanField(default=True)  # Whether user can see this response
    is_internal = models.BooleanField(default=False)  # Internal notes
    
    def __str__(self):
        return f"Response to {self.complaint.reference_number} by {self.admin.username}"
    
    class Meta:
        ordering = ['created_at']

class ComplaintUpdate(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='updates')
    status = models.CharField(max_length=20, choices=Complaint.STATUS_CHOICES)
    message = models.TextField()
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='status_updates', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Update to {self.complaint.reference_number}: {self.status}"
    
    class Meta:
        ordering = ['-created_at']

class TicketActivity(models.Model):
    """Track all activities on tickets for audit trail."""
    ACTIVITY_TYPES = [
        ('created', 'Ticket Created'),
        ('assigned', 'Ticket Assigned'),
        ('status_changed', 'Status Changed'),
        ('response_added', 'Response Added'),
        ('escalated', 'Ticket Escalated'),
        ('resolved', 'Ticket Resolved'),
        ('sla_breached', 'SLA Breached'),
        ('reopened', 'Ticket Reopened'),
    ]
    
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    description = models.TextField()
    performed_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ticket_activities')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Additional data (JSON field for flexibility)
    metadata = models.JSONField(default=dict, blank=True)
    
    def __str__(self):
        return f"{self.activity_type} on {self.ticket}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Ticket Activities'

class AdminResponse(models.Model):
    """Detailed admin responses to complaints."""
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='admin_responses')
    admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_responses_given')
    response_text = models.TextField()
    is_solution = models.BooleanField(default=True)  # Whether this is a final solution
    is_internal_note = models.BooleanField(default=False)  # Internal notes not visible to user
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Admin response to {self.complaint.reference_number}"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Admin Response'
        verbose_name_plural = 'Admin Responses'

class Notification(models.Model):
    """System notifications for users and admins."""
    NOTIFICATION_TYPES = [
        ('ticket_created', 'Ticket Created'),
        ('ticket_assigned', 'Ticket Assigned'),
        ('ticket_in_progress', 'Ticket In Progress'),
        ('ticket_resolved', 'Ticket Resolved'),
        ('ticket_escalated', 'Ticket Escalated'),
        ('sla_breach', 'SLA Breach'),
        ('user_feedback', 'User Feedback'),
        ('admin_response', 'Admin Response'),
    ]
    
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    is_read = models.BooleanField(default=False)
    is_email_sent = models.BooleanField(default=False)
    is_sms_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.notification_type} for {self.recipient.username}"
    
    class Meta:
        ordering = ['-created_at']

class TicketResponseLog(models.Model):
    """Log all Gemini AI responses for tracking and analytics."""
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='gemini_responses')
    user_input = models.TextField()  # Original user input
    gemini_response = models.TextField()  # Raw Gemini response
    processed_response = models.TextField()  # Processed/cleaned response
    confidence_score = models.FloatField(blank=True, null=True)
    category_suggestion = models.CharField(max_length=20, choices=Complaint.CATEGORY_CHOICES, blank=True, null=True)
    priority_suggestion = models.CharField(max_length=20, choices=Complaint.PRIORITY_CHOICES, blank=True, null=True)
    can_solve = models.BooleanField(default=False)
    response_type = models.CharField(max_length=25, choices=[
        ('complaint_analysis', 'Complaint Analysis'),
        ('faq_response', 'FAQ Response'),
        ('status_check', 'Status Check'),
        ('satisfaction_feedback', 'Satisfaction Feedback'),
    ])
    processing_time = models.FloatField(blank=True, null=True)  # Time taken to process
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Gemini response for {self.complaint.reference_number}"
    
    class Meta:
        ordering = ['-created_at']

class EscalationRule(models.Model):
    """Rules for automatic escalation."""
    PRIORITY_CHOICES = [
        ('urgent', 'Urgent'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]
    
    name = models.CharField(max_length=100)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES)
    escalation_hours = models.PositiveIntegerField(help_text="Hours after which to escalate")
    escalate_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='escalation_rules')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.name} - {self.priority} priority"
    
    class Meta:
        ordering = ['priority', 'escalation_hours']
