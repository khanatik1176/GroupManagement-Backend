from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

User = get_user_model()


def encode_user_uid(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def build_password_reset_link(user):
    uid = encode_user_uid(user)
    token = default_token_generator.make_token(user)
    frontend_url = settings.FRONTEND_URL.rstrip("/")
    return f"{frontend_url}/reset-password?uid={uid}&token={token}"


def get_user_from_reset_uid(uid):
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        return User.objects.get(pk=user_id)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None


def validate_password_reset_token(uid, token):
    user = get_user_from_reset_uid(uid)
    if user is None or not user.is_active:
        return None
    if not default_token_generator.check_token(user, token):
        return None
    return user


def send_password_reset_email(user):
    reset_link = build_password_reset_link(user)
    subject = "Reset your Nexus Group password"
    message = (
        f"Hi {user.full_name},\n\n"
        f"We received a request to reset your password.\n\n"
        f"Open this link to choose a new password:\n{reset_link}\n\n"
        f"If you did not request this, you can ignore this email.\n\n"
        f"— Nexus Group"
    )
    html_message = (
        f"<p>Hi {user.full_name},</p>"
        f"<p>We received a request to reset your password.</p>"
        f'<p><a href="{reset_link}">Reset your password</a></p>'
        f"<p>If you did not request this, you can ignore this email.</p>"
        f"<p>— Nexus Group</p>"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_message,
        fail_silently=False,
    )
