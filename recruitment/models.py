from django.conf import settings
from django.db import models
from django.utils import timezone


class Company(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RESTRICTED = "RESTRICTED", "Restricted"
        REMOVED = "REMOVED", "Removed"

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=180, unique=True)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    class Meta:
        ordering = ("name", "pk")

    def __str__(self):
        return self.name


class Job(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"
        REMOVED = "REMOVED", "Removed"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="jobs",
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=180, blank=True)
    status = models.CharField(
        max_length=7,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    deadline = models.DateTimeField()

    class Meta:
        ordering = ("deadline", "pk")

    @property
    def is_expired(self):
        return self.deadline <= timezone.now()

    def __str__(self):
        return f"{self.title} at {self.company.name}"


class Resume(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="resumes",
    )
    file = models.FileField(upload_to="resumes/")
    label = models.CharField(max_length=120)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ("-is_default", "label", "pk")

    def __str__(self):
        return self.label


class JobApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        SHORTLISTED = "SHORTLISTED", "Shortlisted"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    job = models.ForeignKey(
        Job,
        on_delete=models.PROTECT,
        related_name="applications",
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="job_applications",
    )
    resume = models.ForeignKey(
        Resume,
        on_delete=models.PROTECT,
        related_name="applications",
    )
    cover_letter = models.TextField(max_length=5000, blank=True)
    status = models.CharField(
        max_length=14,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("job", "applicant"),
                name="recruitment_job_applicant_uniq",
            ),
        ]
        ordering = ("-submitted_at", "-pk")

    def __str__(self):
        return f"{self.applicant} — {self.job}"
