from django.test import TestCase,Client
from django.contrib.auth import get_user_model
from django.core.management import call_command
from gallery.models import *
from datetime import date,timedelta
class GalleryTests(TestCase):
 @classmethod
 def setUpTestData(cls):
  call_command('seed_demo',verbosity=0)
  cls.staff=get_user_model().objects.create_user('testcurator',password='test-pass-654',is_staff=True)
 def test_public_routes(self):
  for route in ['/','/collection/','/artwork/1/','/exhibitions/','/exhibition/1/','/artists/','/artist/1/','/about/','/visit/','/contact/','/track/','/studio/login/','/enquiry/success/','/booking/success/']:
   with self.subTest(route=route):self.assertEqual(self.client.get(route).status_code,200)
 def test_filters(self):
  r=self.client.get('/collection/',{'q':'quieter'});self.assertContains(r,'A quieter kind of chaos');self.assertEqual(len(r.context['artworks']),1)
  self.assertEqual(len(self.client.get('/collection/',{'type':999}).context['artworks']),0)
  prices=list(self.client.get('/collection/',{'sort':'price-low'}).context['artworks'].values_list('price',flat=True));self.assertEqual(prices,sorted(prices))
 def test_enquiry_and_private_tracking(self):
  r=self.client.post('/artwork/1/',{'name':'Test Guest','email':'test@example.com','message':'Tell me more please.'});self.assertRedirects(r,'/enquiry/success/')
  e=Enquiry.objects.get(email='test@example.com');self.assertEqual(e.artwork_id,1)
  self.assertContains(self.client.post('/track/',{'reference':e.reference,'email':'wrong@example.com'}),'No matching enquiry')
  e.reply='We would love to show you around.';e.save()
  self.assertContains(self.client.post('/track/',{'reference':e.reference,'email':e.email}),e.reply)
 def test_visit_validation(self):
  future=date(2027,1,10);e=Exhibition.objects.get(pk=2)
  data={'name':'Visitor','email':'visitor@example.com','exhibition':e.pk,'date':future,'guests':2}
  self.assertRedirects(self.client.post('/visit/',data),'/booking/success/')
  data['guests']=9;self.assertEqual(self.client.post('/visit/',data).status_code,200);self.assertEqual(Booking.objects.count(),1)
  data.update(guests=1,date=date(2027,1,11));self.assertContains(self.client.post('/visit/',data),'closed on Mondays')
  data['date']=date(2020,1,1);self.assertContains(self.client.post('/visit/',data),'today or a future date')
 def test_staff_access(self):
  self.assertEqual(self.client.get('/studio/').status_code,302)
  self.client.force_login(self.staff)
  self.assertEqual(self.client.get('/studio/').status_code,200)
  for s in ['artworks','artists','exhibitions','types','mediums','enquiries','bookings','pages','subscribers']:
   with self.subTest(section=s):self.assertEqual(self.client.get('/studio/'+s+'/').status_code,200)
 def test_create_edit_delete_and_protection(self):
  self.client.force_login(self.staff)
  self.assertEqual(self.client.post('/studio/types/add/',{'name':'Sculpture'}).status_code,302)
  t=ArtType.objects.get(name='Sculpture');self.client.post(f'/studio/types/{t.pk}/edit/',{'name':'Sculptural work'});t.refresh_from_db();self.assertEqual(t.name,'Sculptural work')
  self.client.get(f'/studio/types/{t.pk}/delete/');self.assertTrue(ArtType.objects.filter(pk=t.pk).exists())
  self.client.post(f'/studio/types/{t.pk}/delete/');self.assertFalse(ArtType.objects.filter(pk=t.pk).exists())
  artist=Artist.objects.first();self.client.post(f'/studio/artists/{artist.pk}/delete/');self.assertTrue(Artist.objects.filter(pk=artist.pk).exists())
 def test_reply_profile_password(self):
  self.client.force_login(self.staff);e=Enquiry.objects.first();self.client.post(f'/studio/enquiries/{e.pk}/edit/',{'reply':'Saved reply'});e.refresh_from_db();self.assertEqual(e.reply,'Saved reply')
  self.assertEqual(self.client.get('/studio/profile/').status_code,200);self.assertEqual(self.client.get('/studio/password/').status_code,200)
 def test_subscription(self):
  self.client.post('/subscribe/',{'email':'hello@example.com'});self.client.post('/subscribe/',{'email':'hello@example.com'});self.assertEqual(Subscription.objects.count(),1)
 def test_csrf(self):
  c=Client(enforce_csrf_checks=True);self.assertEqual(c.post('/contact/',{'name':'x'}).status_code,403)
 def test_bad_form(self):
  count=Enquiry.objects.count();self.assertEqual(self.client.post('/contact/',{'name':'Someone','email':'bad','message':'Hi'}).status_code,200);self.assertEqual(count,Enquiry.objects.count())
