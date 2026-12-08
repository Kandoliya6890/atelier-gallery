import os,sys
from django.apps import AppConfig

class GalleryConfig(AppConfig):
 default_auto_field='django.db.models.BigAutoField'
 name='gallery'

 def ready(self):
  # Set ATELIER_MAIL_WORKER=0 to never poll from the web process, or =1 to force it
  # (for example under gunicorn); plain `runserver` starts it automatically.
  setting=os.environ.get('ATELIER_MAIL_WORKER','')
  if setting=='0':return
  autoreload=os.environ.get('RUN_MAIN')=='true'
  serving='runserver' in sys.argv[1:] and (autoreload or '--noreload' in sys.argv[1:])
  if not serving and setting!='1':return
  from .watcher import start
  start()
