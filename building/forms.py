"""Forms for the building app."""
import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Floor, Space

User = get_user_model()

UNIT_CODE_PATTERN = re.compile(r'[A-F]')


def _add_input_class(form):
    """Give every widget the portal's ``input`` CSS class (done once, in one place)."""
    for field in form.fields.values():
        widget = field.widget
        widget.attrs['class'] = f"{widget.attrs.get('class', '')} input".strip()


class SpaceForm(forms.ModelForm):
    """Add / edit a space. Business rules live in ``clean()`` (report section 6.9)."""

    class Meta:
        model = Space
        fields = ['floor', 'name', 'kind', 'unit_code', 'width_mm', 'depth_mm', 'revit_element_id']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Retail Shop G7'}),
            'unit_code': forms.TextInput(attrs={'placeholder': 'A-F', 'autocomplete': 'off'}),
            'width_mm': forms.NumberInput(attrs={'min': 500, 'step': 50, 'inputmode': 'numeric'}),
            'depth_mm': forms.NumberInput(attrs={'min': 500, 'step': 50, 'inputmode': 'numeric'}),
            'revit_element_id': forms.TextInput(attrs={'placeholder': 'Optional, e.g. R-0001',
                                                       'autocomplete': 'off'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Highest floor first would be confusing next to level labels, so order by level.
        self.fields['floor'].queryset = Floor.objects.order_by('level_mm')
        _add_input_class(self)

    def clean_unit_code(self):
        code = (self.cleaned_data.get('unit_code') or '').strip().upper()
        if code and not UNIT_CODE_PATTERN.fullmatch(code):
            raise forms.ValidationError('Use a single apartment letter from A to F.')
        return code

    def clean(self):
        data = super().clean()
        floor = data.get('floor')
        kind = data.get('kind')
        name = data.get('name')
        unit_code = data.get('unit_code', '')

        if (floor and floor.use_type == Floor.Use.RESIDENTIAL
                and kind in ('living', 'bed', 'kitchen') and not unit_code):
            self.add_error('unit_code', 'Rooms on a residential floor must belong to an apartment (A-F).')

        if floor and floor.use_type != Floor.Use.RESIDENTIAL and unit_code:
            self.add_error('unit_code', 'Apartment codes are used on residential floors only.')

        # Friendly message instead of Django's generic "Constraint ... is violated".
        if floor and name and 'unit_code' not in self.errors:
            clash = Space.objects.filter(floor=floor, unit_code=unit_code, name=name)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                self.add_error('name', 'A space with this name already exists in this unit on this floor.')

        return data


class PortalAuthenticationForm(AuthenticationForm):
    """Login form with the portal's styling hooks."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_input_class(self)
        self.fields['username'].widget.attrs.update(
            {'placeholder': 'Your username', 'autocomplete': 'username'})
        self.fields['password'].widget.attrs.update(
            {'placeholder': 'Your password', 'autocomplete': 'current-password'})


class SignUpForm(UserCreationForm):
    """Self-registration. Always creates a read-only viewer (never staff).

    Password rules come from AUTH_PASSWORD_VALIDATORS and are checked once by
    Django itself (the old extra ``clean_password1`` made every error appear twice).
    """
    first_name = forms.CharField(max_length=150, required=False, label='First name')
    email = forms.EmailField(required=False, label='Email')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_input_class(self)
        self.fields['username'].widget.attrs.update(
            {'placeholder': 'Choose a username', 'autocomplete': 'username'})
        self.fields['first_name'].widget.attrs.update(
            {'placeholder': 'Optional', 'autocomplete': 'given-name'})
        self.fields['email'].widget.attrs.update(
            {'placeholder': 'Optional', 'autocomplete': 'email'})
        for name in ('password1', 'password2'):
            self.fields[name].help_text = ''      # the template shows a short hint instead

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email', '')
        user.first_name = self.cleaned_data.get('first_name', '')
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user
