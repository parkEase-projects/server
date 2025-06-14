import re

def validate_email(email):
    if not email:
        return "Email is required"
    # Simple regex for email validation
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    if not re.match(pattern, email):
        return "Please enter a valid email address"
    return None

def validate_phone(phone):
    if not phone:
        return "Phone number is required"
    # Check for exactly 10 digits
    if not re.fullmatch(r'\d{10}', phone):
        return "Phone number must be exactly 10 digits"
    return None 