from django import forms
from .models import Complaint, Ticket, ComplaintUpdate, ComplaintResponse, AdminResponse


class ComplaintForm(forms.ModelForm):
    """Form for submitting complaints."""
    
    class Meta:
        model = Complaint
        fields = ['title', 'message', 'category', 'priority', 'attachments']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter complaint title'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe your complaint in detail'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-control'}),
            'attachments': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default values
        self.fields['category'].initial = 'general'
        self.fields['priority'].initial = 'medium'


class ComplaintResponseForm(forms.Form):
    """Form for admin responses to complaints."""
    
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 6, 
            'placeholder': 'Enter your response or solution to the complaint...'
        }),
        label='Response'
    )
    is_solution = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='Mark as final solution'
    )
    is_internal_note = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='Internal note (not visible to user)'
    )


class TicketUpdateForm(forms.ModelForm):
    """Form for updating ticket information."""
    
    class Meta:
        model = Ticket
        fields = ['assigned_agent']
        widgets = {
            'assigned_agent': forms.Select(attrs={'class': 'form-control'}),
        }


class ComplaintStatusUpdateForm(forms.ModelForm):
    """Form for updating complaint status."""
    
    class Meta:
        model = ComplaintUpdate
        fields = ['status', 'message']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Add a note about this status update'}),
        }
    
    def __init__(self, *args, **kwargs):
        complaint = kwargs.pop('complaint', None)
        super().__init__(*args, **kwargs)
        if complaint:
            # Filter out current status from choices
            current_status = complaint.status
            choices = [(choice[0], choice[1]) for choice in Complaint.STATUS_CHOICES 
                      if choice[0] != current_status]
            self.fields['status'].choices = choices


class ComplaintSearchForm(forms.Form):
    """Form for searching complaints."""
    
    search = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search complaints...'}))
    status = forms.ChoiceField(choices=[('', 'All Statuses')] + Complaint.STATUS_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    category = forms.ChoiceField(choices=[('', 'All Categories')] + Complaint.CATEGORY_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    priority = forms.ChoiceField(choices=[('', 'All Priorities')] + Complaint.PRIORITY_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
