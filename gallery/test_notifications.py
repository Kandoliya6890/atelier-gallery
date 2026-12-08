import smtplib
from datetime import timedelta
from unittest.mock import patch,MagicMock
import json
from django.test import TestCase,Client,override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.management import call_command
from .models import SiteSettings,Enquiry,Exhibition,Booking,EmailNotification
from .forms import SiteSettingsForm
from .credentials import encrypt_secret,get_app_password
from .notifications import enqueue,enqueue_reply,deliver,process_outbox,queue_due_reminders,can_retry,send_pending_for

APP_PASSWORD='abcdefghijklmnop'
@override_settings(SECRET_KEY='test-only-long-key-not-a-real-credential')
class NotificationTests(TestCase):
 def setUp(self):
  self.cfg=SiteSettings.load();self.cfg.sender_email='gallery@gmail.com';self.cfg.encrypted_app_password=encrypt_secret(APP_PASSWORD);self.cfg.save()
  self.enquiry=Enquiry.objects.create(name='Customer <script>',email='visitor@example.com',message='Tell me more')
  self.show=Exhibition.objects.create(title='A new perspective',subtitle='Art',start_date=timezone.localdate()-timedelta(days=5),end_date=timezone.localdate()+timedelta(days=60),description='A show')
  self.booking=Booking.objects.create(name='Visitor',email='visitor@example.com',date=timezone.localdate()+timedelta(days=1),exhibition=self.show,guests=2)
  self.admin=get_user_model().objects.create_user('administrator',password='test-strong-123',is_superuser=True,is_staff=True)
  self.staff=get_user_model().objects.create_user('staff',password='test-strong-456',is_staff=True)
 def test_app_password_encrypted_and_masked(self):
  self.assertNotIn(APP_PASSWORD,self.cfg.encrypted_app_password);self.assertEqual(get_app_password(self.cfg),APP_PASSWORD)
  self.client.force_login(self.admin);r=self.client.get('/studio/settings/');self.assertNotContains(r,APP_PASSWORD);self.assertNotContains(r,self.cfg.encrypted_app_password)
 def test_password_wrong_encryption_secret(self):
  with override_settings(SECRET_KEY='a-different-secret'):
   with self.assertRaises(ValueError):get_app_password(self.cfg)
 def test_settings_superuser_only(self):
  self.assertEqual(self.client.get('/studio/settings/').status_code,302)
  self.client.force_login(self.staff);self.assertEqual(self.client.get('/studio/settings/').status_code,403)
  self.assertEqual(self.client.get('/studio/email-log/').status_code,200)
 def test_settings_form_only_needs_gmail_address(self):
  f=SiteSettingsForm({'sender_email':'gallery@gmail.com'},instance=SiteSettings())
  self.assertTrue(f.is_valid(),f.errors)
  self.assertNotIn('contact_email',f.fields);self.assertNotIn('social-0-label',f.fields)
  f=SiteSettingsForm({},instance=self.cfg);self.assertFalse(f.is_valid());self.assertIn('sender_email',f.errors)
 def test_blank_password_preserves_saved_password(self):
  f=SiteSettingsForm({'sender_email':self.cfg.sender_email},instance=self.cfg)
  self.assertTrue(f.is_valid(),f.errors);f.save();self.cfg.refresh_from_db();self.assertEqual(get_app_password(self.cfg),APP_PASSWORD)
 def test_password_replace_clear_and_space_tolerant(self):
  f=SiteSettingsForm({'sender_email':self.cfg.sender_email,'app_password':'qrst uvwx zy12 3456'},instance=self.cfg);self.assertTrue(f.is_valid(),f.errors);f.save();self.assertEqual(get_app_password(self.cfg),'qrstuvwxzy123456')
  data={'sender_email':self.cfg.sender_email};data['clear_app_password']='on';f=SiteSettingsForm(data,instance=self.cfg);self.assertTrue(f.is_valid(),f.errors);f.save();self.assertEqual(self.cfg.encrypted_app_password,'')
 def test_short_app_password_rejected(self):
  f=SiteSettingsForm({'sender_email':self.cfg.sender_email,'app_password':'too-short'},instance=self.cfg);self.assertFalse(f.is_valid());self.assertIn('app_password',f.errors)
 def test_public_pages_no_longer_show_contact_or_socials(self):
  r=self.client.get('/contact/');self.assertEqual(r.status_code,200);self.assertNotContains(r,'mailto:')
 def test_receipt_outbox_is_unique(self):
  a=enqueue('enquiry_receipt',self.enquiry);b=enqueue('enquiry_receipt',self.enquiry);self.assertEqual(a.pk,b.pk);self.assertEqual(a.status,'pending');self.assertNotIn(APP_PASSWORD,json.dumps(a.payload));self.assertIn('&lt;script&gt;',a.payload['html']);self.assertEqual(a.payload['reply_to'],'gallery@gmail.com')
 def test_admin_alert_queued_for_enquiry_and_booking(self):
  enqueue('enquiry_receipt',self.enquiry);enqueue('booking_confirmation',self.booking)
  alerts=EmailNotification.objects.filter(kind='admin_alert')
  self.assertEqual(alerts.count(),2);self.assertEqual(set(alerts.values_list('recipient',flat=True)),{'gallery@gmail.com'})
  note=alerts.get(enquiry=self.enquiry);self.assertIn('Customer',note.payload['text']);self.assertIn('visitor@example.com',note.payload['text'])
  visit=alerts.get(booking=self.booking);self.assertIn('2 guest(s)',visit.payload['text'])
 def test_public_submission_queues_without_network(self):
  with patch('gallery.notifications.smtplib.SMTP') as network:
   r=self.client.post('/contact/',{'name':'Customer','email':'new@example.com','message':'Hello'});self.assertEqual(r.status_code,302);self.assertTrue(EmailNotification.objects.filter(recipient='new@example.com',kind='enquiry_receipt',status='pending').exists());self.assertTrue(EmailNotification.objects.filter(recipient='gallery@gmail.com',kind='admin_alert',status='pending').exists());network.assert_not_called()
 def test_curator_reply_queued_only_when_changed(self):
  self.client.force_login(self.staff);url=f'/studio/enquiries/{self.enquiry.pk}/edit/'
  self.client.post(url,{'reply':'Here is our reply'});self.client.post(url,{'reply':'Here is our reply'});self.assertEqual(EmailNotification.objects.filter(kind='enquiry_reply').count(),1)
  self.client.post(url,{'reply':'Updated reply'});self.assertEqual(EmailNotification.objects.filter(kind='enquiry_reply').count(),2)
  self.assertFalse(EmailNotification.objects.filter(kind='admin_alert').exists())
 def test_booking_confirmation_queued(self):
  event=enqueue('booking_confirmation',self.booking);self.assertEqual(event.booking,self.booking);self.assertIn('2 guest(s)',event.payload['text'])
 def test_day_before_reminder_timing_and_dedupe(self):
  local=timezone.localtime();early=local.replace(hour=8,minute=0,second=0);late=local.replace(hour=10,minute=0,second=0)
  self.assertEqual(queue_due_reminders(early),0);self.assertEqual(queue_due_reminders(late),1);self.assertEqual(queue_due_reminders(late),0)
  e=EmailNotification.objects.get(kind='visit_reminder');self.assertEqual(e.visit_date,self.booking.date);self.assertEqual(e.recipient,'visitor@example.com')
 def test_reminders_need_a_configured_address(self):
  self.cfg.sender_email='';self.cfg.save();self.assertEqual(queue_due_reminders(timezone.localtime().replace(hour=14)),0)
 def test_gmail_success_and_no_second_send(self):
  e=enqueue('enquiry_receipt',self.enquiry)
  with patch('gallery.notifications.smtplib.SMTP') as smtp:
   server=smtp.return_value
   self.assertEqual(deliver(e.pk),'accepted');self.assertEqual(deliver(e.pk),'unchanged');self.assertEqual(smtp.call_count,1)
   smtp.assert_called_once_with('smtp.gmail.com',587,timeout=20);server.starttls.assert_called_once()
   server.login.assert_called_once_with('gallery@gmail.com',APP_PASSWORD)
   message=server.send_message.call_args.args[0]
   self.assertEqual(message['To'],'visitor@example.com');self.assertEqual(message['Reply-To'],'gallery@gmail.com');self.assertEqual(message['Subject'],e.subject)
   self.assertIn('text/plain',message.as_string().lower());self.assertIn('text/html',message.as_string().lower())
   server.quit.assert_called_once()
  e.refresh_from_db();self.assertEqual(e.provider_id,f'<atelier.{e.token}@gmail.com>');self.assertEqual(e.status,'accepted')
 def test_connection_failure_retries_with_same_message_id(self):
  e=enqueue('enquiry_receipt',self.enquiry)
  with patch('gallery.notifications.smtplib.SMTP',side_effect=OSError('not connected')):self.assertEqual(deliver(e.pk),'failed')
  e.refresh_from_db();self.assertIsNotNone(e.next_attempt_at);self.assertNotIn(APP_PASSWORD,e.last_error)
  e.next_attempt_at=timezone.now()-timedelta(seconds=1);e.save()
  with patch('gallery.notifications.smtplib.SMTP') as smtp:self.assertEqual(deliver(e.pk),'accepted');self.assertEqual(smtp.return_value.send_message.call_args.args[0]['Message-ID'],f'<atelier.{e.token}@gmail.com>')
  e.refresh_from_db();self.assertEqual(e.attempts,2)
 def test_authentication_error_sanitized_no_auto_retry(self):
  e=enqueue('enquiry_receipt',self.enquiry)
  with patch('gallery.notifications.smtplib.SMTP') as smtp:smtp.return_value.starttls.return_value=None;smtp.return_value.login.side_effect=smtplib.SMTPAuthenticationError(535,b'PRIVATE RAW MESSAGE');deliver(e.pk)
  e.refresh_from_db();self.assertEqual(e.status,'failed');self.assertIsNone(e.next_attempt_at);self.assertNotIn('PRIVATE',e.last_error)
 def test_missing_password_does_not_contact_provider(self):
  e=enqueue('enquiry_receipt',self.enquiry);self.cfg.encrypted_app_password='';self.cfg.save()
  with patch('gallery.notifications.smtplib.SMTP') as network:self.assertEqual(deliver(e.pk),'configuration');network.assert_not_called()
 def test_deleted_booking_skips_send(self):
  e=enqueue('visit_reminder',self.booking);self.booking.delete()
  with patch('gallery.notifications.smtplib.SMTP') as network:self.assertEqual(deliver(e.pk),'skipped');network.assert_not_called()
 def test_expired_retry_blocked(self):
  e=enqueue('enquiry_receipt',self.enquiry);e.status='failed';e.first_attempt_at=timezone.now()-timedelta(hours=25);e.save();self.assertFalse(can_retry(e))
 def test_test_email_requires_explicit_post(self):
  self.client.force_login(self.admin);self.client.get('/studio/settings/');self.assertFalse(EmailNotification.objects.filter(kind='test').exists())
  with patch('gallery.notifications.smtplib.SMTP'):
   r=self.client.post('/studio/settings/',{'action':'test','recipient':'test@example.com'})
  self.assertEqual(r.status_code,302);self.assertTrue(EmailNotification.objects.filter(kind='test',recipient='test@example.com').exists())
 def test_test_email_sends_without_a_worker(self):
  self.client.force_login(self.admin)
  with patch('gallery.notifications.smtplib.SMTP') as smtp:
   r=self.client.post('/studio/settings/',{'action':'test','recipient':'test@example.com'})
  self.assertEqual(r.status_code,302);self.assertEqual(EmailNotification.objects.get(kind='test').status,'accepted')
  self.assertEqual(smtp.return_value.send_message.call_count,1)
 def test_visit_dispatches_after_commit_without_blocking(self):
  day=timezone.localdate()+timedelta(days=2)
  while day.weekday()==0:day+=timedelta(days=1)
  with patch('gallery.views.send_pending_for') as dispatched:
   with self.captureOnCommitCallbacks(execute=True):
    r=self.client.post('/visit/',{'name':'Visitor','email':'visitor@example.com','exhibition':self.show.pk,'date':day.isoformat(),'guests':2})
  self.assertEqual(r.status_code,302)
  booking=Booking.objects.filter(email='visitor@example.com').order_by('-pk').first()
  dispatched.assert_called_once_with(booking)
  self.assertEqual(EmailNotification.objects.filter(status='pending').count(),2)
 def test_visit_receipt_and_alert_send_in_one_pass(self):
  enqueue('booking_confirmation',self.booking)
  with patch('gallery.notifications.smtplib.SMTP') as smtp:
   results=send_pending_for(self.booking,wait=True)
  self.assertEqual(results,['accepted','accepted'])
  self.assertEqual(EmailNotification.objects.filter(status='accepted').count(),2)
  self.assertEqual(smtp.return_value.send_message.call_count,2)
 def test_test_email_requires_credentials(self):
  self.cfg.encrypted_app_password='';self.cfg.save();self.client.force_login(self.admin)
  self.client.post('/studio/settings/',{'action':'test','recipient':'test@example.com'});self.assertFalse(EmailNotification.objects.filter(kind='test').exists())
 def test_email_settings_csrf(self):
  c=Client(enforce_csrf_checks=True);c.force_login(self.admin);self.assertEqual(c.post('/studio/settings/',{'sender_email':'changed@gmail.com'}).status_code,403)
 def test_reminder_dry_run_makes_no_changes(self):
  from io import StringIO
  out=StringIO()
  with patch('gallery.notifications.smtplib.SMTP') as network:call_command('process_notifications','--dry-run',stdout=out);network.assert_not_called()
  self.assertEqual(EmailNotification.objects.count(),0);self.assertIn('No changes',out.getvalue())
