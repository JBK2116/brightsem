import asyncio
import datetime
import logging
from urllib.parse import urlencode

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import From, HtmlContent, Mail, PlainTextContent, To
from src.config.settings import get_settings
from src.email.exceptions import EmailSendError

settings = get_settings()

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self) -> None:
        pass

    async def send_verification_email(
        self, recipient: str, raw_token: str, expires_at: datetime.datetime
    ) -> None:
        """Send the email-verification message with its token link.

        Args:
            recipient: The recipient's email address.
            raw_token: The raw verification token to embed in the link.
            expires_at: When the token expires.

        Raises:
            EmailSendError: If the email fails to send.
        """
        url = self._build_url(path="verify-email", recipient=recipient, raw_token=raw_token)
        await self._send(
            recipient=recipient,
            subject="Verify your email address",
            heading="Verify your email address",
            body="Confirm your email address to finish setting up your BrightSem account.",
            cta_text="Verify email address",
            cta_url=url,
            expires_at=expires_at,
        )

    async def send_reset_password_email(
        self, recipient: str, raw_token: str, expires_at: datetime.datetime
    ) -> None:
        """Send the password-reset message with its token link.

        Args:
            recipient: The recipient's email address.
            raw_token: The raw reset token to embed in the link.
            expires_at: When the token expires.

        Raises:
            EmailSendError: If the email fails to send.
        """
        url = self._build_url(path="reset-password", recipient=recipient, raw_token=raw_token)
        await self._send(
            recipient=recipient,
            subject="Reset your password",
            heading="Reset your password",
            body="Use the button below to choose a new password for your BrightSem account.",
            cta_text="Reset password",
            cta_url=url,
            expires_at=expires_at,
        )

    async def _send(
        self,
        *,
        recipient: str,
        subject: str,
        heading: str,
        body: str,
        cta_text: str,
        cta_url: str,
        expires_at: datetime.datetime,
    ) -> None:
        """Build and deliver a transactional email through SendGrid."""
        validity = self._validity(expires_at)
        message = Mail(
            from_email=From(settings.SENDGRID_EMAIL_FROM),
            to_emails=[To(recipient)],
            subject=subject,
            html_content=HtmlContent(
                self._render_html(
                    heading=heading,
                    body=body,
                    cta_text=cta_text,
                    cta_url=cta_url,
                    validity=validity,
                )
            ),
            plain_text_content=PlainTextContent(
                f"{heading}\n\n{body}\n\n{cta_url}\n\n{validity}\n\n"
                "If you didn't request this, you can safely ignore this email."
            ),
        )
        client = SendGridAPIClient(settings.SENDGRID_API_KEY)
        try:
            await asyncio.to_thread(client.send, message)
        except Exception as exc:
            logger.exception("failed to send %r email to %s", subject, recipient)
            raise EmailSendError(recipient=recipient) from exc

    def _build_url(self, path: str, recipient: str, raw_token: str) -> str:
        """Build the absolute token link for the given path."""
        base = "http://localhost:5173" if settings.IS_DEV else "https://brightsem.com"
        query = urlencode({"email": recipient, "token": raw_token})
        return f"{base}/{path}?{query}"

    @staticmethod
    def _validity(expires_at: datetime.datetime) -> str:
        """Describe how long the token remains valid."""
        remaining = expires_at - datetime.datetime.now(tz=datetime.UTC)
        seconds = max(int(remaining.total_seconds()), 0)
        minutes = (seconds + 59) // 60  # round up to the nearest minute
        if minutes < 1:
            return "This link expires in less than a minute."
        if minutes < 60:
            return f"This link expires in {minutes} minute{'s' if minutes != 1 else ''}."
        hours, _ = divmod(minutes, 60)
        if hours < 24:
            return f"This link expires in {hours} hour{'s' if hours != 1 else ''}."
        days = hours // 24
        return f"This link expires in {days} day{'s' if days != 1 else ''}."

    @staticmethod
    def _render_html(
        *,
        heading: str,
        body: str,
        cta_text: str,
        cta_url: str,
        validity: str,
    ) -> str:
        """Render the branded HTML email body using the light palette."""
        return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{heading}</title>
  </head>
  <body style="margin:0;padding:0;background-color:#f6f7f8;font-family:Arial,Helvetica,sans-serif;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f6f7f8;padding:32px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:480px;background-color:#ffffff;border:1px solid #e3e9f1;border-radius:8px;">
            <tr>
              <td style="padding:32px 32px 24px 32px;">
                <p style="margin:0 0 8px 0;font-size:13px;font-weight:700;color:#006fbf;">BrightSem</p>
                <h1 style="margin:0 0 16px 0;font-size:20px;line-height:1.3;color:#202122;">{heading}</h1>
                <p style="margin:0 0 24px 0;font-size:15px;line-height:1.6;color:#494c4e;">{body}</p>
                <table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 24px 0;">
                  <tr>
                    <td style="border-radius:6px;background-color:#006fbf;">
                      <a href="{cta_url}" style="display:inline-block;padding:12px 24px;font-size:15px;font-weight:600;color:#ffffff;text-decoration:none;border-radius:6px;">{cta_text}</a>
                    </td>
                  </tr>
                </table>
                <p style="margin:0 0 8px 0;font-size:13px;line-height:1.5;color:#5f6569;">If the button doesn't work, copy and paste this link into your browser:</p>
                <p style="margin:0;font-size:13px;line-height:1.5;word-break:break-all;"><a href="{cta_url}" style="color:#006fbf;">{cta_url}</a></p>
              </td>
            </tr>
            <tr>
              <td style="padding:16px 32px 24px 32px;border-top:1px solid #e3e9f1;">
                <p style="margin:0 0 4px 0;font-size:12px;line-height:1.5;color:#5f6569;">{validity}</p>
                <p style="margin:0;font-size:12px;line-height:1.5;color:#5f6569;">If you didn't request this, you can safely ignore this email.</p>
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""  # noqa: E501
