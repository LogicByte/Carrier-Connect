from django import forms

from .models import Comment, Post


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ("body", "visibility")
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "class": "form-control post-composer-text",
                    "rows": 5,
                    "placeholder": "Share an update with your network...",
                    "maxlength": 2000,
                }
            ),
            "visibility": forms.Select(attrs={"class": "form-select"}),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ("body",)
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "class": "form-control comment-input",
                    "rows": 2,
                    "placeholder": "Add a thoughtful comment...",
                    "maxlength": 1000,
                }
            ),
        }
