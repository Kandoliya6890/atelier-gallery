"""An in-process mail worker so no second terminal is needed.

The durable outbox stays the source of truth: this thread only polls it for queued
messages and tomorrow's reminders. Atomic claims in notifications.deliver() make it
safe to also run `manage.py process_notifications --watch` against the same database.
"""
import logging,threading,time

INTERVAL=30
logger=logging.getLogger('gallery.mail')
_thread=None

def _loop(interval):
 from django.db import close_old_connections
 from .credentials import has_app_password
 from .models import SiteSettings
 from .notifications import process_outbox,queue_due_reminders
 while True:
  try:
   close_old_connections()
   cfg=SiteSettings.load()
   if cfg.sender_email and has_app_password(cfg):
    queue_due_reminders()
    process_outbox(50)
  except Exception:
   # A transient database or network problem must not stop the loop.
   logger.exception('Mail worker pass failed; retrying in %s seconds.',interval)
  finally:
   time.sleep(interval)

def start(interval=INTERVAL):
 global _thread
 if _thread is not None and _thread.is_alive():return _thread
 _thread=threading.Thread(target=_loop,args=(interval,),name='atelier-mail-worker',daemon=True)
 _thread.start()
 logger.info('In-process mail worker started (every %s seconds).',interval)
 return _thread
