import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent.parent
SECRET_KEY=os.environ.get('DJANGO_SECRET_KEY','local-demo-only-change-before-deployment-atelier-2026')
DEBUG=os.environ.get('DJANGO_DEBUG','1')=='1'
ALLOWED_HOSTS=os.environ.get('DJANGO_ALLOWED_HOSTS','*').split(',')
SITE_ORIGIN=os.environ.get('SITE_ORIGIN','').rstrip('/')
CSRF_TRUSTED_ORIGINS=['https://*.e2b.app']+([SITE_ORIGIN] if SITE_ORIGIN else [])
INSTALLED_APPS=['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','gallery']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF='config.urls'
TEMPLATES=[{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages','gallery.context.site']}}]
WSGI_APPLICATION='config.wsgi.application'
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':BASE_DIR/'db.sqlite3'}}
if os.environ.get('DB_ENGINE')=='mysql':
 DATABASES={'default':{'ENGINE':'django.db.backends.mysql','NAME':os.environ.get('DB_NAME','atelier'),'USER':os.environ.get('DB_USER','atelier'),'PASSWORD':os.environ.get('DB_PASSWORD',''),'HOST':os.environ.get('DB_HOST','127.0.0.1'),'PORT':os.environ.get('DB_PORT','3306'),'OPTIONS':{'charset':'utf8mb4'}}}
AUTH_PASSWORD_VALIDATORS=[{'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator'},{'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'}]
LANGUAGE_CODE='en-us'
TIME_ZONE='Asia/Kolkata'
USE_TZ=True
STATIC_URL='/static/'
STATICFILES_DIRS=[BASE_DIR/'static']
STATIC_ROOT=BASE_DIR/'staticfiles'
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
LOGIN_URL='/studio/login/'
LOGIN_REDIRECT_URL='/studio/'
LOGOUT_REDIRECT_URL='/'
X_FRAME_OPTIONS='SAMEORIGIN'
# Gmail SMTP is the only email sender. The outbox worker reads the encrypted app password from SiteSettings.
EMAIL_BACKEND=os.environ.get('EMAIL_BACKEND','django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST=os.environ.get('GMAIL_SMTP_HOST','smtp.gmail.com')
EMAIL_PORT=int(os.environ.get('GMAIL_SMTP_PORT','587'))
EMAIL_USE_TLS=True
EMAIL_HOST_USER=os.environ.get('GMAIL_ADDRESS','')
EMAIL_HOST_PASSWORD=os.environ.get('GMAIL_APP_PASSWORD','')
DEFAULT_FROM_EMAIL=os.environ.get('DEFAULT_FROM_EMAIL','Atelier <noreply@localhost>')
SESSION_COOKIE_HTTPONLY=True
if not DEBUG:
 SESSION_COOKIE_SECURE=True
 CSRF_COOKIE_SECURE=True
 SECURE_CONTENT_TYPE_NOSNIFF=True
# Allow Arena's cross-origin live-preview iframe in development only.
# Production retains clickjacking protection through XFrameOptionsMiddleware.
if DEBUG:
 MIDDLEWARE=[m for m in MIDDLEWARE if m!='django.middleware.clickjacking.XFrameOptionsMiddleware']
