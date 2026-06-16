from django.conf import settings
from django.db import models


class EventType(models.TextChoices):
    FOOD = "food", "Food"
    TOUR = "tour", "Tour"
    TREAT = "treat", "Treat"


class FoodPost(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    place_name = models.CharField(max_length=200)
    place_latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    place_longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    event_type = models.CharField(
        max_length=10,
        choices=EventType.choices,
        default=EventType.FOOD,
    )
    is_treat = models.BooleanField(default=False)
    treat_giver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="food_treats_given",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_posts",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.is_treat = self.event_type == EventType.TREAT
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class RSVPStatus(models.TextChoices):
    JOIN = "join", "Joining"
    NOT_JOIN = "not_join", "Not joining"


class FoodPostRSVP(models.Model):
    post = models.ForeignKey(
        FoodPost,
        on_delete=models.CASCADE,
        related_name="rsvps",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_post_rsvps",
    )
    status = models.CharField(max_length=10, choices=RSVPStatus.choices)
    responded_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("post", "user")

    def __str__(self):
        return f"{self.user_id} -> {self.post_id} ({self.status})"


class FoodPostVote(models.Model):
    VOTE_UP = 1
    VOTE_DOWN = -1
    VOTE_CHOICES = [
        (VOTE_UP, "Upvote"),
        (VOTE_DOWN, "Downvote"),
    ]

    post = models.ForeignKey(
        FoodPost,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_post_votes",
    )
    value = models.SmallIntegerField(choices=VOTE_CHOICES)
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("post", "user")

    def __str__(self):
        return f"{self.user_id} -> {self.post_id} ({self.value})"


class FoodPostComment(models.Model):
    post = models.ForeignKey(
        FoodPost,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_post_comments",
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment on {self.post_id} by {self.author_id}"


class FoodPostCommentVote(models.Model):
    VOTE_UP = 1
    VOTE_DOWN = -1
    VOTE_CHOICES = [
        (VOTE_UP, "Upvote"),
        (VOTE_DOWN, "Downvote"),
    ]

    comment = models.ForeignKey(
        FoodPostComment,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_post_comment_votes",
    )
    value = models.SmallIntegerField(choices=VOTE_CHOICES)
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("comment", "user")

    def __str__(self):
        return f"{self.user_id} -> comment {self.comment_id} ({self.value})"


class FoodPoll(models.Model):
    question = models.CharField(max_length=300)
    place_name = models.CharField(max_length=200)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_polls",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.question


class PollOption(models.Model):
    poll = models.ForeignKey(
        FoodPoll,
        on_delete=models.CASCADE,
        related_name="options",
    )
    text = models.CharField(max_length=200)

    def __str__(self):
        return self.text


class PollVote(models.Model):
    poll = models.ForeignKey(
        FoodPoll,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    option = models.ForeignKey(
        PollOption,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="poll_votes",
    )
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("poll", "user")
