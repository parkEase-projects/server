from flask_mail import Mail, Message
from flask import current_app
from threading import Thread
import logging

# Initialize Flask-Mail
mail = Mail()

def init_mail(app):
    """Initialize Flask-Mail with the app"""
    mail.init_app(app)

def send_async_email(app, msg):
    """Send email asynchronously"""
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            logging.error(f"Failed to send email: {str(e)}")

def send_email(subject, recipients, text_body, html_body=None):
    """Send an email using Flask-Mail"""
    try:
        msg = Message(
            subject,
            sender=current_app.config['MAIL_DEFAULT_SENDER'],
            recipients=recipients
        )
        msg.body = text_body
        if html_body:
            msg.html = html_body

        # Send email asynchronously
        Thread(
            target=send_async_email,
            args=(current_app._get_current_object(), msg)
        ).start()
        
        return True
    except Exception as e:
        logging.error(f"Failed to send email: {str(e)}")
        return False

def send_welcome_email(user, password=None):
    """Send welcome email to newly registered user. If password is provided, include it."""
    subject = "Welcome to ParkEase!"
    if password:
        text_body = f"""
        Dear {user.username},

        Welcome to ParkEase! Your security staff account has been created.

        Your login credentials are:
        Username: {user.username}
        Password: {password}

        Please log in and change your password as soon as possible.

        Best regards,
        The ParkEase Team
        """
        html_body = f"""
        <html>
            <body>
                <h2>Welcome to ParkEase!</h2>
                <p>Dear {user.username},</p>
                <p>Your security staff account has been created.</p>
                <p><b>Your login credentials are:</b></p>
                <ul>
                    <li>Username: {user.username}</li>
                    <li>Password: {password}</li>
                </ul>
                <p><b>Please log in and change your password as soon as possible.</b></p>
                <br>
                <p>Best regards,<br>The ParkEase Team</p>
            </body>
        </html>
        """
    else:
        text_body = f"""
        Dear {user.username},

        Welcome to ParkEase! Your account has been successfully created.

        You can now log in to your account and start using our parking services.

        Best regards,
        The ParkEase Team
        """
        html_body = f"""
        <html>
            <body>
                <h2>Welcome to ParkEase!</h2>
                <p>Dear {user.username},</p>
                <p>Welcome to ParkEase! Your account has been successfully created.</p>
                <p>You can now log in to your account and start using our parking services.</p>
                <br>
                <p>Best regards,<br>The ParkEase Team</p>
            </body>
        </html>
        """
    return send_email(subject, [user.email], text_body, html_body)

def send_password_change_email(user):
    """Send password change notification email"""
    subject = "Your ParkEase Password Has Been Changed"
    text_body = f"""
    Dear {user.username},

    Your ParkEase account password has been successfully changed.

    If you did not make this change, please contact our support team immediately.

    Best regards,
    The ParkEase Team
    """
    html_body = f"""
    <html>
        <body>
            <h2>Password Change Notification</h2>
            <p>Dear {user.username},</p>
            <p>Your ParkEase account password has been successfully changed.</p>
            <p><strong>If you did not make this change, please contact our support team immediately.</strong></p>
            <br>
            <p>Best regards,<br>The ParkEase Team</p>
        </body>
    </html>
    """
    return send_email(subject, [user.email], text_body, html_body) 