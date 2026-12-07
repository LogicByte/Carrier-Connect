from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import UserProfile


@override_settings(ALLOWED_HOSTS=["localhost"])
class UserProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="member@example.test",
            password="test-password",
            first_name="Casey",
            last_name="Taylor",
        )

    def test_new_user_automatically_gets_profile(self):
        self.assertTrue(UserProfile.objects.filter(user=self.user).exists())

    def test_public_profile_shows_public_posts_only(self):
        from networking.models import Post

        public_post = Post.objects.create(author=self.user, body="Public update")
        Post.objects.create(
            author=self.user,
            body="Private update",
            visibility=Post.Visibility.PRIVATE,
        )

        response = self.client.get(
            reverse("accounts:profile", kwargs={"username": self.user.email}),
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Public update")
        self.assertNotContains(response, "Private update")
        self.assertEqual(
            [post.pk for post in response.context["posts"]],
            [public_post.pk],
        )

    def test_profile_edit_updates_email_and_profile_fields(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:edit_profile"),
            {
                "email": "casey@example.test",
                "display_name": "Casey T.",
                "headline": "Software Engineer",
                "bio": "Building useful things.",
            },
            HTTP_HOST="localhost",
        )

        self.assertRedirects(
            response,
            reverse(
                "accounts:profile",
                kwargs={"username": "casey@example.test"},
            ),
            fetch_redirect_response=False,
        )
        self.user.refresh_from_db()
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.email, "casey@example.test")
        self.assertEqual(self.user.profile.display_name, "Casey T.")
        self.assertEqual(self.user.profile.headline, "Software Engineer")
        self.assertEqual(self.user.profile.bio, "Building useful things.")

    def test_logout_requires_post_and_logs_out(self):
        self.client.force_login(self.user)
        get_response = self.client.get(
            reverse("accounts:logout"),
            HTTP_HOST="localhost",
        )
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(
            reverse("accounts:logout"),
            HTTP_HOST="localhost",
        )
        self.assertRedirects(
            post_response,
            reverse("accounts:login"),
            fetch_redirect_response=False,
        )
        self.assertNotIn("_auth_user_id", self.client.session)
