from django import forms
from django.contrib.auth.forms import AuthenticationForm


from app.models import User


class AdminLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "class": "admin-input",
                "placeholder": "Username",
                "autofocus": True,
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "admin-input",
                "placeholder": "Password",
            }
        )
    )


class AdminProfileForm(forms.ModelForm):

    class Meta:

        model = User

        fields = [
            "full_name",
            "email",
            "phone_number",
            "address",
        ]

        widgets = {

            "full_name": forms.TextInput(
                attrs={"class": "settings-input"}
            ),

            "email": forms.EmailInput(
                attrs={"class": "settings-input"}
            ),

            "phone_number": forms.TextInput(
                attrs={"class": "settings-input"}
            ),

            "address": forms.TextInput(
                attrs={"class": "settings-input"}
            ),

        }


from app.models import Report


class AdminReportForm(forms.ModelForm):

    class Meta:
        model = Report

        fields = [
            "status",
            "admin_remarks",
            "after_photo",
        ]

        widgets = {
            "status": forms.Select(
                attrs={"class": "admin-input"}
            ),

            "admin_remarks": forms.Textarea(
                attrs={
                    "class": "admin-input",
                    "rows": 4,
                    "placeholder": "Enter remarks about this report...",
                }
            ),

            "after_photo": forms.FileInput(
                attrs={
                    "class": "admin-input",
                    "accept": "image/*",
                }
            ),
        }

    def clean_after_photo(self):

        photo = self.cleaned_data.get("after_photo")

        if photo and "after_photo" in self.files:
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    "The image must not exceed 5 MB."
                )

        return photo

    def clean(self):

        cleaned_data = super().clean()

        status = cleaned_data.get("status")
        remarks = cleaned_data.get("admin_remarks")
        after_photo = cleaned_data.get("after_photo")

        if status == Report.Status.REJECTED:
            if not remarks or not remarks.strip():
                self.add_error(
                    "admin_remarks",
                    "Please provide a reason for rejecting this report."
                )

        if status == Report.Status.RESOLVED:
            if not after_photo:
                self.add_error(
                    "after_photo",
                    "Please upload a photo of the cleaned location."
                )

        return cleaned_data


from app.models import WasteCategory


class AdminCategoryForm(forms.ModelForm):

    class Meta:

        model = WasteCategory

        fields = [
            "name",
            "is_active",
        ]

        widgets = {

            "name": forms.TextInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "e.g. Plastic Waste",
                    "maxlength": 100,
                }
            ),

            "is_active": forms.CheckboxInput(
                attrs={"class": "category-checkbox"}
            ),

        }

    def clean_name(self):

        name = self.cleaned_data["name"].strip()

        categories = WasteCategory.objects.filter(
            name__iexact=name
        )

        if self.instance.pk:
            categories = categories.exclude(
                pk=self.instance.pk
            )

        if categories.exists():
            raise forms.ValidationError(
                "A category with this name already exists."
            )

        return name  


from urllib.parse import urlsplit
from django.utils import timezone
from app.models import CommunityEvent


class AdminEventForm(forms.ModelForm):

    class Meta:

        model = CommunityEvent

        fields = [
            "title",
            "photo",
            "description",
            "place_name",
            "event_date",
            "google_form_link",
        ]

        widgets = {

            "title": forms.TextInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "Enter event title"
                }
            ),

            "photo": forms.FileInput(
                attrs={
                    "class": "admin-input",
                    "accept": "image/*"
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "class": "admin-input",
                    "rows": 6,
                    "placeholder": "Describe the event..."
                }
            ),

            "place_name": forms.TextInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "Enter event location"
                }
            ),

            "event_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "admin-input",
                    "type": "date"
                }
            ),

            "google_form_link": forms.URLInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "https://forms.gle/..."
                }
            ),

        }

    # Frontend Date Validation

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        today = timezone.localdate()

        self.original_event_date = (
            self.instance.event_date
            if self.instance.pk
            else None
        )

        minimum_date = today

        # Allow existing completed events to retain their date

        if (
            self.original_event_date
            and self.original_event_date < today
        ):

            minimum_date = self.original_event_date

        self.fields["event_date"].widget.attrs["min"] = (
            minimum_date.isoformat()
        )

    # Backend Date Validation

    def clean_event_date(self):

        event_date = self.cleaned_data["event_date"]

        today = timezone.localdate()

        if event_date < today:

            # Allow editing without changing the original past date

            if (
                self.instance.pk
                and event_date == self.original_event_date
            ):

                return event_date

            raise forms.ValidationError(
                "Event date cannot be in the past. "
                "Please select today's date or a future date."
            )

        return event_date

    # Photo Validation

    def clean_photo(self):

        photo = self.cleaned_data.get("photo")

        if photo and "photo" in self.files:

            if photo.size > 5 * 1024 * 1024:

                raise forms.ValidationError(
                    "Image size must not exceed 5 MB."
                )

        return photo

    # Google Forms Link Validation

    def clean_google_form_link(self):

        link = self.cleaned_data["google_form_link"]

        url = urlsplit(link)

        valid = url.scheme == "https" and (

            (
                url.netloc == "forms.gle"
                and bool(url.path.strip("/"))
            )

            or

            (
                url.netloc == "docs.google.com"
                and url.path.startswith("/forms/")
            )

        )

        if not valid:

            raise forms.ValidationError(
                "Enter a valid Google Forms link."
            )

        return link


    class Meta:
        model = CommunityEvent

        fields = [
            "title",
            "photo",
            "description",
            "place_name",
            "event_date",
            "google_form_link",
        ]

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "Enter event title"
                }
            ),
            "photo": forms.FileInput(
                attrs={
                    "class": "admin-input",
                    "accept": "image/*"
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "admin-input",
                    "rows": 6,
                    "placeholder": "Describe the event..."
                }
            ),
            "place_name": forms.TextInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "Enter event location"
                }
            ),
            "event_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "class": "admin-input",
                    "type": "date"
                }
            ),
            "google_form_link": forms.URLInput(
                attrs={
                    "class": "admin-input",
                    "placeholder": "https://forms.gle/..."
                }
            ),
        }

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")

        if photo and "photo" in self.files:
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    "Image size must not exceed 5 MB."
                )

        return photo

    def clean_google_form_link(self):
        link = self.cleaned_data["google_form_link"]
        url = urlsplit(link)

        valid = url.scheme == "https" and (
            (
                url.netloc == "forms.gle"
                and bool(url.path.strip("/"))
            )
            or (
                url.netloc == "docs.google.com"
                and url.path.startswith("/forms/")
            )
        )

        if not valid:
            raise forms.ValidationError(
                "Enter a valid Google Forms link."
            )

        return link              