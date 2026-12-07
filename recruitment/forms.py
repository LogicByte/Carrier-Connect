from django import forms

from .models import JobApplication, Resume


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ("resume", "cover_letter")
        widgets = {
            "resume": forms.Select(attrs={"class": "form-select"}),
            "cover_letter": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 7,
                    "maxlength": 5000,
                    "placeholder": "Tell the hiring team why this role is a good fit.",
                }
            ),
        }

    def __init__(self, applicant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["resume"].queryset = Resume.objects.filter(
            owner=applicant
        ).order_by("-is_default", "label")
        self.fields["resume"].empty_label = "Choose a saved resume"
