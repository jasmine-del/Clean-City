from django import forms
from pathlib import Path
from uuid import uuid4

from django.contrib.auth import get_user_model

from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
    PasswordResetForm,
    SetPasswordForm,
    PasswordChangeForm,
)

from .models import Report


User = get_user_model()


class StyledFormMixin:

    def style_fields(self):

        for field in self.fields.values():

            field.widget.attrs["class"] = "form-control"

            field.widget.attrs["placeholder"] = field.label


class RegisterForm(StyledFormMixin, UserCreationForm):

    class Meta:

        model = User

        fields = (
            "full_name",
            "username",
            "email",
            "phone_number",
            "address"
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class LoginForm(StyledFormMixin, AuthenticationForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class ProfileForm(StyledFormMixin, forms.ModelForm):

    class Meta:

        model = User

        fields = (
            "full_name",
            "email",
            "phone_number",
            "address"
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class CustomPasswordChangeForm(
    StyledFormMixin,
    PasswordChangeForm
):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class CustomPasswordResetForm(
    StyledFormMixin,
    PasswordResetForm
):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class CustomSetPasswordForm(
    StyledFormMixin,
    SetPasswordForm
):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()


class ReportForm(StyledFormMixin, forms.ModelForm):

    class Meta:

        model = Report

        fields = (
            "category",
            "description",
            "photo",
            "audio",
            "latitude",
            "longitude"
        )

        widgets = {

            "latitude": forms.HiddenInput(),

            "longitude": forms.HiddenInput(),

            "description": forms.Textarea(
                attrs={"rows": 4}
            ),

        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.style_fields()

        self.fields["category"].queryset = (

            self.fields["category"].queryset.filter(
                is_active=True
            )

        )

        self.fields["category"].empty_label = (
            "Select waste category"
        )

        self.fields["category"].widget.attrs["class"] = (
            "form-select"
        )

        # Photo and audio are optional
        self.fields["photo"].required = False

        self.fields["audio"].required = False

        self.fields["photo"].widget.attrs["accept"] = (
            "image/*"
        )

        self.fields["audio"].widget.attrs["accept"] = (
            "audio/*,.webm,.m4a,.mp4,.ogg,.wav,.mp3"
        )

        self.fields["latitude"].error_messages["required"] = (
            "Please click on the map to select the waste location."
        )

        self.fields["longitude"].error_messages["required"] = (
            "Please click on the map to select the waste location."
        )

    def clean_audio(self):

        audio = self.cleaned_data.get("audio")

        # Allow report without audio
        if not audio:
            return audio

        # Maximum size: 10 MB
        if not 0 < audio.size <= 10 * 1024 * 1024:

            raise forms.ValidationError(
                "Audio must not exceed 10 MB."
            )

        ext = Path(audio.name).suffix.lower()

        header = audio.read(64)

        audio.seek(0)

        valid = {

            ".webm": header.startswith(b"\x1a\x45\xdf\xa3"),

            ".ogg": header.startswith(b"OggS"),

            ".m4a": header[4:8] == b"ftyp",

            ".mp4": header[4:8] == b"ftyp",

            ".wav": (
                header.startswith(b"RIFF")
                and header[8:12] == b"WAVE"
            ),

            ".mp3": (
                header.startswith(b"ID3")
                or (
                    len(header) > 1
                    and header[0] == 255
                    and header[1] & 224 == 224
                )
            ),

        }

        if not valid.get(ext, False):

            raise forms.ValidationError(
                "Please upload a valid audio file."
            )

        audio.name = uuid4().hex + ext

        return audio