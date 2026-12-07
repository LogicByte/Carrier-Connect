from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ApplicationForm
from .models import Company, Job, JobApplication


def job_list_view(request):
    now = timezone.now()
    jobs = (
        Job.objects.filter(
            company__status=Company.Status.ACTIVE,
            status=Job.Status.OPEN,
            deadline__gt=now,
        )
        .select_related("company")
        .order_by("deadline", "pk")
    )
    page_obj = Paginator(jobs, 12).get_page(request.GET.get("page"))
    return render(request, "recruitment/job_list.html", {"page_obj": page_obj})


def job_detail_view(request, job_id):
    job = get_object_or_404(
        Job.objects.select_related("company").filter(
            company__status=Company.Status.ACTIVE,
            status__in=(Job.Status.OPEN, Job.Status.CLOSED),
        ),
        pk=job_id,
    )
    application = None
    if request.user.is_authenticated:
        application = JobApplication.objects.filter(
            job=job,
            applicant=request.user,
        ).first()
    return render(
        request,
        "recruitment/job_detail.html",
        {
            "job": job,
            "application": application,
            "has_applied": application is not None,
        },
    )


@login_required
@transaction.atomic
def apply_view(request, job_id):
    job = get_object_or_404(
        Job.objects.select_for_update(of=("self",)).select_related("company"),
        pk=job_id,
    )
    now = timezone.now()
    if (
        job.status != Job.Status.OPEN
        or job.deadline <= now
        or job.company.status != Company.Status.ACTIVE
    ):
        messages.error(request, "This job is no longer accepting applications.")
        return render(
            request,
            "recruitment/job_detail.html",
            {"job": job, "application": None, "has_applied": False},
            status=409,
        )

    existing_application = JobApplication.objects.filter(
        job=job,
        applicant=request.user,
    ).first()
    if existing_application:
        messages.error(request, "You have already applied for this job.")
        return render(
            request,
            "recruitment/job_detail.html",
            {
                "job": job,
                "application": existing_application,
                "has_applied": True,
            },
            status=409,
        )

    form = ApplicationForm(
        request.user,
        request.POST if request.method == "POST" else None,
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                application = form.save(commit=False)
                application.job = job
                application.applicant = request.user
                application.save()
        except IntegrityError:
            existing_application = JobApplication.objects.filter(
                job=job,
                applicant=request.user,
            ).first()
            if existing_application is None:
                raise
            messages.error(request, "You have already applied for this job.")
            return render(
                request,
                "recruitment/job_detail.html",
                {
                    "job": job,
                    "application": existing_application,
                    "has_applied": True,
                },
                status=409,
            )

        messages.success(request, "Your application has been submitted.")
        return redirect("recruitment:job_detail", job_id=job.pk)

    if request.method == "POST":
        messages.error(request, "Please correct the errors below and try again.")

    return render(
        request,
        "recruitment/apply.html",
        {
            "job": job,
            "form": form,
            "has_resumes": form.fields["resume"].queryset.exists(),
        },
    )
