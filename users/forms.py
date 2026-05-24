from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

class UserRegisterForm(UserCreationForm):
    """
    Extends the default UserCreationForm to include a mandatory email field.
    Includes custom validation to prevent duplicate email registrations.
    """
    email = forms.EmailField(
        required=True, 
        help_text="Required. A valid email address for your e-tickets."
    )

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean_email(self):
        """
        Validate that the provided email is not already associated with another account.
        """
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email address is already registered with another account.")
        return email