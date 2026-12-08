"""Authenticated encryption for the Gmail app password. No secrets in templates or logs."""
import base64,hashlib,os
from cryptography.fernet import Fernet,InvalidToken
from django.conf import settings

def cipher():
 # Use a separate stable encryption secret in production; SECRET_KEY is a local fallback.
 material=os.environ.get('EMAIL_CREDENTIAL_SECRET',settings.SECRET_KEY)
 key=base64.urlsafe_b64encode(hashlib.sha256(('atelier-email-v1:'+material).encode()).digest())
 return Fernet(key)
def encrypt_secret(value):return cipher().encrypt(value.encode()).decode() if value else ''
def get_app_password(config):
 if config.encrypted_app_password:
  try:return cipher().decrypt(config.encrypted_app_password.encode()).decode()
  except (InvalidToken,ValueError,UnicodeDecodeError):raise ValueError('Stored Gmail app password cannot be decrypted. Re-enter it in Email settings.') from None
 return os.environ.get('GMAIL_APP_PASSWORD','') or os.environ.get('EMAIL_HOST_PASSWORD','')
def has_app_password(config):return bool(config.encrypted_app_password or os.environ.get('GMAIL_APP_PASSWORD') or os.environ.get('EMAIL_HOST_PASSWORD'))
