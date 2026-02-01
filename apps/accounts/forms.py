from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

class UserRegistrationForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=[
            (User.Role.STUDENT, 'Student'),
            (User.Role.RECRUITER, 'Recruiter'),
            (User.Role.COLLEGE, 'College Authority'),
        ],
        required=True,
        widget=forms.Select(attrs={'class': 'select select-bordered w-full'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'role', 'phone_number')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'input input-bordered w-full', 'placeholder': 'Choose a username'}),
            'email': forms.EmailInput(attrs={'class': 'input input-bordered w-full', 'placeholder': 'Enter your email'}),
            'phone_number': forms.TextInput(attrs={'class': 'input input-bordered w-full', 'placeholder': 'Phone Number'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        if commit:
            user.save()
        return user
