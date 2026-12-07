from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Company, Job, JobApplication, Resume


@override_settings(ALLOWED_HOSTS=["localhost"])
class RecruitmentTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.applicant = user_model.objects.create_user(
            email="applicant@example.test",
            password="test-password",
        )
        self.other_user = user_model.objects.create_user(
            email="other@example.test",
            password="test-password",
        )
        self.company = Company.objects.create(
            name="Example Company",
            slug="example-company",
        )
        self.job = Job.objects.create(
            company=self.company,
            title="Junior Developer",
            description="Build useful software.",
            location="Remote",
            status=Job.Status.OPEN,
            deadline=timezone.now() + timedelta(days=3),
        )
        self.resume = Resume.objects.create(
            owner=self.applicant,
            file="resumes/applicant.pdf",
            label="My resume",
            is_default=True,
        )
        self.client.force_login(self.applicant)

    def test_is_expired_is_derived_from_deadline(self):
        self.assertFalse(self.job.is_expired)
        self.job.deadline = timezone.now() - timedelta(seconds=1)
        self.assertTrue(self.job.is_expired)

    def test_job_list_only_shows_open_unexpired_jobs_for_active_companies(self):
        expired_job = Job.objects.create(
            company=self.company,
            title="Expired role",
            description="No longer available.",
            status=Job.Status.OPEN,
            deadline=timezone.now() - timedelta(days=1),
        )
        closed_job = Job.objects.create(
            company=self.company,
            title="Closed role",
            description="No longer available.",
            status=Job.Status.CLOSED,
            deadline=timezone.now() + timedelta(days=1),
        )
        restricted_company = Company.objects.create(
            name="Restricted Company",
            slug="restricted-company",
            status=Company.Status.RESTRICTED,
        )
        restricted_job = Job.objects.create(
            company=restricted_company,
            title="Restricted role",
            description="Not listed.",
            status=Job.Status.OPEN,
            deadline=timezone.now() + timedelta(days=1),
        )

        response = self.client.get(
            reverse("recruitment:job_list"),
            HTTP_HOST="localhost",
        )

        listed_jobs = list(response.context["page_obj"].object_list)
        self.assertEqual([job.pk for job in listed_jobs], [self.job.pk])
        self.assertNotIn(expired_job, listed_jobs)
        self.assertNotIn(closed_job, listed_jobs)
        self.assertNotIn(restricted_job, listed_jobs)

    def test_anonymous_job_detail_offers_sign_in_to_apply(self):
        response = self.client_class().get(
            reverse("recruitment:job_detail", args=[self.job.pk]),
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in to apply")

    def test_application_submission_and_duplicate_conflict(self):
        apply_url = reverse("recruitment:apply", args=[self.job.pk])
        response = self.client.post(
            apply_url,
            {
                "resume": self.resume.pk,
                "cover_letter": "I am excited to apply.",
            },
            HTTP_HOST="localhost",
        )

        self.assertRedirects(
            response,
            reverse("recruitment:job_detail", args=[self.job.pk]),
            fetch_redirect_response=False,
        )
        application = JobApplication.objects.get(
            job=self.job,
            applicant=self.applicant,
        )
        self.assertEqual(application.resume, self.resume)
        self.assertEqual(application.cover_letter, "I am excited to apply.")

        duplicate_response = self.client.post(
            apply_url,
            {"resume": self.resume.pk},
            HTTP_HOST="localhost",
        )
        self.assertEqual(duplicate_response.status_code, 409)
        self.assertEqual(
            JobApplication.objects.filter(
                job=self.job,
                applicant=self.applicant,
            ).count(),
            1,
        )

    def test_application_rejects_another_users_resume_and_closed_jobs(self):
        another_resume = Resume.objects.create(
            owner=self.other_user,
            file="resumes/other.pdf",
            label="Other resume",
        )
        apply_url = reverse("recruitment:apply", args=[self.job.pk])
        response = self.client.post(
            apply_url,
            {"resume": another_resume.pk},
            HTTP_HOST="localhost",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            JobApplication.objects.filter(
                job=self.job,
                applicant=self.applicant,
            ).exists()
        )

        self.job.status = Job.Status.CLOSED
        self.job.save(update_fields=["status"])
        closed_response = self.client.post(
            apply_url,
            {"resume": self.resume.pk},
            HTTP_HOST="localhost",
        )
        self.assertEqual(closed_response.status_code, 409)
        self.assertFalse(
            JobApplication.objects.filter(
                job=self.job,
                applicant=self.applicant,
            ).exists()
        )
