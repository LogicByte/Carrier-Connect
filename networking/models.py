from django.conf import settings
from django.db import models
from django.db.models import F, Q


class PostQuerySet(models.QuerySet):
    def visible_to(self, user):
        posts = self.filter(status=Post.Status.ACTIVE)
        if getattr(user, "is_authenticated", False):
            return posts.filter(
                Q(visibility=Post.Visibility.PUBLIC) | Q(author_id=user.pk)
            )
        return posts.filter(visibility=Post.Visibility.PUBLIC)


class PostManager(models.Manager.from_queryset(PostQuerySet)):
    pass


class Post(models.Model):
    class Visibility(models.TextChoices):
        PUBLIC = "PUBLIC", "Public"
        PRIVATE = "PRIVATE", "Private"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        REMOVED = "REMOVED", "Removed"
        DELETED = "DELETED", "Deleted"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="posts",
    )
    body = models.TextField(max_length=2000, blank=True)
    visibility = models.CharField(
        max_length=7,
        choices=Visibility.choices,
        default=Visibility.PUBLIC,
    )
    status = models.CharField(
        max_length=7,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    edited_at = models.DateTimeField(auto_now=True)

    objects = PostManager()

    class Meta:
        ordering = ("-created_at", "-pk")

    def __str__(self):
        return f"Post {self.pk} by {self.author_id}"


class PostImage(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="posts/%Y/%m/")
    order = models.SmallIntegerField(default=0)

    class Meta:
        ordering = ("order", "pk")

    def __str__(self):
        return f"Image {self.pk} for post {self.post_id}"


class Follow(models.Model):
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="following",
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="followers",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("follower", "followed"),
                name="networking_follow_pair_uniq",
            ),
            models.CheckConstraint(
                condition=~Q(follower=F("followed")),
                name="networking_follow_no_self",
            ),
        ]

    def __str__(self):
        return f"{self.follower_id} follows {self.followed_id}"


class Like(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="likes",
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "post"),
                condition=Q(post__isnull=False),
                name="networking_like_user_post_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.user_id} likes post {self.post_id}"


class Comment(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="authored_comments",
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    body = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")

    def __str__(self):
        return f"Comment {self.pk} by {self.author_id}"
