from django import forms
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import BlogPost, ScholarshipUpdate


class AdminSignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    access_code = forms.CharField(widget=forms.PasswordInput)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'access_code')

    def clean_access_code(self):
        access_code = self.cleaned_data['access_code']
        if access_code != settings.ADMIN_SIGNUP_CODE:
            raise forms.ValidationError('Invalid admin signup code.')
        return access_code

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.is_staff = True
        if commit:
            user.save()
        return user


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ('title', 'content', 'is_published')


class ScholarshipUpdateForm(forms.ModelForm):
    class Meta:
        model = ScholarshipUpdate
        fields = ('title', 'summary', 'application_link', 'deadline', 'is_published')
