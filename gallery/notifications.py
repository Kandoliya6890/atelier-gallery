"""Transactional outbox and Gmail delivery. Network calls happen only in the worker.

Mail is sent with a Gmail account and a 16-character Google app password over
Gmail's TLS SMTP endpoint. The SMTP server accepting a message does not prove
inbox delivery. No passwords or raw provider errors are written to the log.
"""
import os,smtplib,ssl,hashlib,threading
from datetime import timedelta
from email.message import EmailMessage
from email.utils import formataddr
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string
from django.db.models import F,Q,Value
from django.db.models.functions import Coalesce
from .models import SiteSettings,EmailNotification,Booking,Enquiry,SitePage
from .credentials import get_app_password

SENDER_NAME='Atelier'
REMINDER_HOUR=9

def site_origin():
 return (os.environ.get('SITE_ORIGIN') or getattr(settings,'SITE_ORIGIN','') or '').rstrip('/')

def enqueue(kind,record=None,*,recipient=None,dedupe_key=None):
 cfg=SiteSettings.load()
 target=recipient or record.email
 key=dedupe_key or f'{kind}/{record.reference}'
 if EmailNotification.objects.filter(dedupe_key=key).exists():return EmailNotification.objects.get(dedupe_key=key)
 context={'name':record.name if record else 'curator','sender_name':SENDER_NAME,'reference':record.reference if record else '','reply':'','details':'','cta_label':'Explore the gallery','cta_url':site_origin(),'footer_note':'Keep this email for your records. If you did not request this, please contact the gallery.'}
 if kind=='enquiry_receipt':
  context.update(label='ENQUIRY RECEIVED',heading='A good beginning.',message='Thank you for getting in touch. Your enquiry is with our curators. We usually reply within two working days.',details=str(record.artwork or 'General enquiry'),cta_label='Track your enquiry')
  subject=f'We received your enquiry · {record.reference}'
 elif kind=='enquiry_reply':
  context.update(label='THE CONVERSATION CONTINUES',heading='A note from our curators.',message='There’s a new response to your enquiry.',reply=record.reply,details=str(record.artwork or 'General enquiry'),cta_label='View your enquiry')
  subject=f'A reply from the atelier · {record.reference}'
 elif kind in ['booking_confirmation','visit_reminder']:
  reminder=kind=='visit_reminder'
  location=SitePage.objects.filter(key='contact').values_list('content',flat=True).first() or record.exhibition.location
  details=f'{record.exhibition.title}\n{record.date:%A, %d %B %Y}\n{record.guests} guest(s) · 10:00–18:00 IST\n{location}'
  context.update(label='YOUR GALLERY VISIT',heading='A little art, tomorrow.' if reminder else 'See you at the atelier.',message='A friendly reminder: your gallery visit is tomorrow. Bring your curiosity—we’ll take care of the art.' if reminder else 'Your free gallery visit is reserved. We can’t wait to see what catches your eye.',details=details,cta_label='Plan your visit')
  subject=f'{"Your visit is tomorrow" if reminder else "Your visit is confirmed"} · {record.reference}'
 elif kind=='admin_alert':
  # The administrator is the reader here, not the customer.
  context['name']=SENDER_NAME
  if isinstance(record,Booking):
   context.update(label='NEW VISIT BOOKED',heading='A visit is on the calendar.',message=f'{record.name} reserved a free gallery visit. Reply directly to this email to reach them.',details=f'{record.name} · {record.email}\n{record.exhibition.title}\n{record.date:%A, %d %B %Y}\n{record.guests} guest(s)',cta_label='Open the studio')
   subject=f'New visit booking · {record.reference}'
  else:
   context.update(label='NEW ENQUIRY',heading='Someone is curious.',message=f'{record.name} sent an enquiry through the gallery. Reply from the studio to continue the conversation.',details=f'{record.name} · {record.email}\n{record.message}',cta_label='Open the studio')
   subject=f'New enquiry · {record.reference}'
 elif kind=='test':
  context.update(label='EMAIL CONNECTION TEST',heading='The thread is connected.',message='This test confirms that the gallery can send email through your Gmail account and app password.',footer_note='A test email requested by a gallery administrator.')
  subject=f'{SENDER_NAME} · email connection test'
 else:raise ValueError('Unknown notification type')
 if context['cta_url'] and kind.startswith('enquiry'):context['cta_url']=context['cta_url']+'/track/'
 elif context['cta_url'] and kind in ['booking_confirmation','visit_reminder']:context['cta_url']=context['cta_url']+'/visit/'
 elif context['cta_url'] and kind=='admin_alert':context['cta_url']=context['cta_url']+'/studio/'
 context.update(subject=subject,preview=subject)
 body=render_to_string('emails/transactional.html',context)
 text='\n\n'.join(s for s in [context['heading'],f"Hello {context['name']},",context['message'],context['reference'],context['details'],context['reply'],context['cta_url'],context['footer_note']] if s)
 # Mail always comes from, and replies go to, the connected Gmail address.
 payload={'from':formataddr((SENDER_NAME,cfg.sender_email)),'to':[target],'subject':subject,'html':body,'text':text}
 if cfg.sender_email:payload['reply_to']=cfg.sender_email
 active=bool(cfg.sender_email)
 kwargs={'dedupe_key':key,'kind':kind,'recipient':target,'subject':subject,'payload':payload,'status':'pending' if active else 'skipped','next_attempt_at':timezone.now() if active else None,'last_error':'' if active else 'Add the Gmail address and app password before sending.'}
 if kind.startswith('enquiry') or (kind=='admin_alert' and isinstance(record,Enquiry)):kwargs['enquiry']=record
 if kind in ['booking_confirmation','visit_reminder'] or (kind=='admin_alert' and isinstance(record,Booking)):kwargs.update(booking=record,visit_date=record.date)
 event=EmailNotification.objects.get_or_create(dedupe_key=key,defaults=kwargs)[0]
 # Alert the gallery's own Gmail inbox about new activity.
 if kind in ['enquiry_receipt','booking_confirmation'] and cfg.sender_email:
  enqueue('admin_alert',record,recipient=cfg.sender_email,dedupe_key=f'admin_alert/{kind}/{record.reference}')
 return event

def enqueue_reply(enquiry):
 # Same response text is not resent accidentally. A new edited response gets a new event.
 fingerprint=hashlib.sha256(enquiry.reply.encode()).hexdigest()
 return enqueue('enquiry_reply',enquiry,dedupe_key=f'enquiry_reply/{enquiry.reference}/{fingerprint}')

def queue_due_reminders(now=None):
 now=now or timezone.now();local=timezone.localtime(now);cfg=SiteSettings.load()
 if not cfg.sender_email or local.hour<REMINDER_HOUR:return 0
 tomorrow=local.date()+timedelta(days=1);queued=0
 for booking in Booking.objects.select_related('exhibition').filter(date=tomorrow):
  key=f'visit_reminder/{booking.reference}/{tomorrow.isoformat()}'
  if not EmailNotification.objects.filter(dedupe_key=key).exists():
   enqueue('visit_reminder',booking,dedupe_key=key);queued+=1
 return queued

def _set_failed(event,message,*,retry=False):
 event.status='failed';event.processing_at=None;event.last_error=message
 # Retry with backoff, at most five attempts within the safety window.
 if retry and event.attempts<5 and event.first_attempt_at and timezone.now()-event.first_attempt_at<timedelta(hours=22):
  event.next_attempt_at=timezone.now()+timedelta(minutes=[1,5,15,60,120][min(event.attempts-1,4)])
 else:event.next_attempt_at=None
 event.save(update_fields=['status','processing_at','last_error','next_attempt_at'])

def can_retry(event):
 return event.status=='failed' and event.attempts<5 and (not event.first_attempt_at or timezone.now()-event.first_attempt_at<timedelta(hours=23))

def send_now(event):
 # One immediate attempt; anything that fails stays queued for the worker to retry.
 return deliver(event.pk) if event else 'unchanged'

def send_pending_for(record,wait=False):
 # The customer-facing receipt and the gallery's own copy go out together, right after commit.
 linked=Q(booking=record) if isinstance(record,Booking) else Q(enquiry=record)
 ids=list(EmailNotification.objects.filter(status='pending').filter(linked|Q(dedupe_key__contains=record.reference)).values_list('pk',flat=True))
 def run():return [deliver(pk) for pk in ids]
 if wait:return run()
 # Gmail's handshake takes seconds, so the visitor is not kept waiting for it. Failures stay queued.
 worker=threading.Thread(target=run,name='atelier-send-now',daemon=True);worker.start();return worker

def _smtp_send(cfg,event,password):
 payload=event.payload
 message=EmailMessage()
 message['From']=payload['from']
 message['To']=', '.join(payload['to'])
 message['Subject']=payload['subject']
 message['Message-ID']=f'<atelier.{event.token}@gmail.com>'
 if payload.get('reply_to'):message['Reply-To']=payload['reply_to']
 message.set_content(payload['text'])
 message.add_alternative(payload['html'],subtype='html')
 host=os.environ.get('GMAIL_SMTP_HOST') or getattr(settings,'EMAIL_HOST','smtp.gmail.com')
 port=int(os.environ.get('GMAIL_SMTP_PORT') or getattr(settings,'EMAIL_PORT',587))
 context=ssl.create_default_context()
 if port==465:server=smtplib.SMTP_SSL(host,port,timeout=20,context=context)
 else:
  server=smtplib.SMTP(host,port,timeout=20);server.starttls(context=context)
 try:
  server.login(cfg.sender_email,password)
  server.send_message(message)
 finally:
  try:server.quit()
  except (smtplib.SMTPException,OSError):pass
 return message['Message-ID']

def deliver(pk):
 cfg=SiteSettings.load()
 if not cfg.sender_email:return 'configuration'
 try:password=get_app_password(cfg)
 except ValueError:return 'configuration'
 if not password:return 'configuration'
 now=timezone.now()
 # Atomic claim prevents overlapping workers from sending the same row concurrently.
 candidates=EmailNotification.objects.filter(pk=pk,status__in=['pending','failed'],next_attempt_at__lte=now)
 claimed=candidates.update(status='processing',processing_at=now,first_attempt_at=Coalesce('first_attempt_at',Value(now)),attempts=F('attempts')+1)
 if not claimed:return 'unchanged'
 event=EmailNotification.objects.get(pk=pk)
 if event.kind.startswith('enquiry') and not event.enquiry_id:
  event.status='skipped';event.last_error='The related enquiry was deleted.';event.next_attempt_at=None;event.processing_at=None;event.save();return 'skipped'
 if event.kind=='admin_alert' and event.enquiry_id and not Enquiry.objects.filter(pk=event.enquiry_id).exists():
  event.status='skipped';event.last_error='The related enquiry was deleted.';event.next_attempt_at=None;event.processing_at=None;event.save();return 'skipped'
 if event.kind in ['booking_confirmation','visit_reminder']:
  b=event.booking
  if not b or b.date!=event.visit_date or b.date<timezone.localdate():
   event.status='skipped';event.last_error='The visit was deleted, rescheduled, or has already passed.';event.next_attempt_at=None;event.processing_at=None;event.save();return 'skipped'
  if event.kind=='visit_reminder' and b.date!=timezone.localdate()+timedelta(days=1):
   event.status='skipped';event.last_error='The one-day-before reminder window has passed.';event.next_attempt_at=None;event.processing_at=None;event.save();return 'skipped'
 if event.attempts>5 or now-event.first_attempt_at>timedelta(hours=23):
  _set_failed(event,'Retry safety window expired. Check the email log and Gmail before attempting a new send.');return 'failed'
 try:provider_id=_smtp_send(cfg,event,password)
 except smtplib.SMTPAuthenticationError:
  _set_failed(event,'Gmail rejected the sender address or app password. Check two-step verification and generate a new app password.');return 'failed'
 except smtplib.SMTPRecipientsRefused:
  _set_failed(event,'Gmail refused the recipient address. Check the email and try again.');return 'failed'
 except smtplib.SMTPSenderRefused:
  _set_failed(event,'Gmail refused the sender address. Use the same Gmail address that owns the app password.');return 'failed'
 except smtplib.SMTPResponseException as exc:
  code=int(getattr(exc,'smtp_code',0) or 0)
  _set_failed(event,f'Gmail returned an error ({code or "unknown"}).',retry=(500<=code<600));return 'failed'
 except (smtplib.SMTPException,OSError,TimeoutError):
  _set_failed(event,'The Gmail connection could not be confirmed. A safe retry is scheduled if attempts remain.',retry=True);return 'failed'
 except ValueError:
  _set_failed(event,'The email could not be composed. Check the sender and recipient addresses.');return 'failed'
 event.status='accepted';event.accepted_at=timezone.now();event.provider_id=(provider_id or '')[:150];event.last_error='';event.next_attempt_at=None;event.processing_at=None;event.save(update_fields=['status','accepted_at','provider_id','last_error','next_attempt_at','processing_at'])
 return 'accepted'

def process_outbox(limit=50):
 now=timezone.now()
 # A crashed worker's claim can be reclaimed; the same Message-ID is reused.
 EmailNotification.objects.filter(status='processing',processing_at__lt=now-timedelta(minutes=10)).update(status='failed',next_attempt_at=now,processing_at=None,last_error='An interrupted send will be retried with the same message ID.')
 ids=list(EmailNotification.objects.filter(status__in=['pending','failed'],next_attempt_at__lte=now).order_by('created').values_list('pk',flat=True)[:limit])
 results={}
 for pk in ids:
  result=deliver(pk);results[result]=results.get(result,0)+1
 return results
