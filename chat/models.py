from django.conf import settings
from django.db import models


class Message(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.username}: {self.content[:30]}"


class ChatPoll(models.Model):
    title = models.CharField(max_length=300)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_polls",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.title


class ChatPollOption(models.Model):
    poll = models.ForeignKey(
        ChatPoll,
        on_delete=models.CASCADE,
        related_name="options",
    )
    text = models.CharField(max_length=200)

    def __str__(self):
        return self.text


class ChatPollVote(models.Model):
    poll = models.ForeignKey(
        ChatPoll,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    option = models.ForeignKey(
        ChatPollOption,
        on_delete=models.CASCADE,
        related_name="votes",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_poll_votes",
    )
    voted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("poll", "user")
