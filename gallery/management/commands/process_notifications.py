import time
from django.core.management.base import BaseCommand,CommandError
from django.db import close_old_connections
from gallery.notifications import queue_due_reminders,process_outbox
from gallery.models import EmailNotification,SiteSettings
from gallery.credentials import has_app_password
class Command(BaseCommand):
 help='Queue tomorrow’s visit reminders and process transactional emails. No keys are logged.'
 def add_arguments(self,parser):
  parser.add_argument('--watch',action='store_true',help='Keep running; otherwise run one batch and exit.')
  parser.add_argument('--interval',type=int,default=30)
  parser.add_argument('--limit',type=int,default=50)
  parser.add_argument('--dry-run',action='store_true',help='Show counts only; do not queue or send anything.')
 def handle(self,*args,**options):
  if options['interval']<5 or not 1<=options['limit']<=500:raise CommandError('Use interval >= 5 seconds and limit 1–500.')
  if options['dry_run']:
   from datetime import timedelta
   from django.utils import timezone
   from gallery.models import Booking
   self.stdout.write(f"Dry run: tomorrow’s visits={Booking.objects.filter(date=timezone.localdate()+timedelta(days=1)).count()}, queued emails={EmailNotification.objects.filter(status='pending').count()}. No changes or network calls.")
   return
  self.stdout.write('Atelier notification worker started. Times use Asia/Kolkata.')
  try:
   while True:
    close_old_connections();cfg=SiteSettings.load()
    if cfg.sender_email and has_app_password(cfg):
     queued=queue_due_reminders();results=process_outbox(options['limit'])
     if queued or results:self.stdout.write(f'Reminders queued={queued}; batch={results}')
    elif not options['watch']:self.stdout.write('Sending paused. Add the Gmail address and app password in studio settings.')
    if not options['watch']:break
    time.sleep(options['interval'])
  except KeyboardInterrupt:self.stdout.write('Worker stopped.')
