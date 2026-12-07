import os
from datetime import timedelta

import django
from django.utils import timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth import get_user_model

from networking.models import Post
from recruitment.models import Company, Job


def get_or_create_demo_user(email, first_name, last_name):
    User = get_user_model()
    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            "first_name": first_name,
            "last_name": last_name,
        },
    )
    if created:
        user.set_password("CareerConnectDemo123!")
        user.save(update_fields=["password"])
    return user


def main():
    student_one = get_or_create_demo_user(
        "maya.student@careerconnect.test",
        "Maya",
        "Rahman",
    )
    student_two = get_or_create_demo_user(
        "liam.student@careerconnect.test",
        "Liam",
        "Chen",
    )

    company, _ = Company.objects.get_or_create(
        slug="northstar-labs",
        defaults={
            "name": "Northstar Labs",
            "status": Company.Status.ACTIVE,
        },
    )
    Job.objects.get_or_create(
        company=company,
        title="Junior Software Engineer",
        defaults={
            "description": (
                "Join Northstar Labs to build thoughtful tools for growing teams. "
                "We welcome curious early-career developers who enjoy learning "
                "and collaborating."
            ),
            "location": "Dhaka / Hybrid",
            "status": Job.Status.OPEN,
            "deadline": timezone.now() + timedelta(days=30),
        },
    )

    demo_posts = (
        (student_one, "Excited to share that I have started building my portfolio."),
        (student_two, "Looking forward to connecting with more people in tech."),
    )
    for author, body in demo_posts:
        Post.objects.get_or_create(
            author=author,
            body=body,
            defaults={
                "visibility": Post.Visibility.PUBLIC,
                "status": Post.Status.ACTIVE,
            },
        )

    print("Demo seed complete: 2 users, 1 company, 1 open job, and 2 posts.")


if __name__ == "__main__":
    main()
