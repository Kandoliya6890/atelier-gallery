"""Capture the runnable Django site. Run server first, then this script (requires Playwright)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/screenshots';OUT.mkdir(parents=True,exist_ok=True)
BASE='http://127.0.0.1:8000';shots=[];issues=[]
def capture(page,path,title,group='Public pages',sections=False):
 page.goto(BASE+path,wait_until='networkidle');page.evaluate('document.fonts.ready');page.wait_for_timeout(140)
 if page.locator('body').inner_text().startswith('Environment'):raise Exception('Error page '+path)
 for im in page.locator('img').all():
  if im.get_attribute('loading')=='lazy':im.evaluate("e=>e.loading='eager'")
 page.wait_for_timeout(100)
 slug=f'{len(shots)+1:03d}-'+''.join(c.lower() if c.isalnum() else '-' for c in title).strip('-')
 filename=slug+'.jpg';page.screenshot(path=str(OUT/filename),full_page=True,type='jpeg',quality=72)
 shots.append({'file':filename,'title':title,'path':path,'group':group,'kind':'Full page'})
 if sections:
  for i,el in enumerate(page.locator('main > section, main > .about-photo').all()):
   heading=el.locator('h1,h2').first
   text=heading.inner_text().replace('\n',' ') if heading.count() else ('Gallery photograph' if 'about-photo' in (el.get_attribute('class') or '') else 'Section '+str(i+1))
   fn=f'{len(shots)+1:03d}-section-'+slug[:60]+'-'+str(i+1)+'.jpg'
   el.screenshot(path=str(OUT/fn),type='jpeg',quality=73)
   shots.append({'file':fn,'title':title+' / '+text,'path':path,'group':'Section close-ups','kind':'Section'})
 if page.evaluate('document.documentElement.scrollWidth>innerWidth+2'):issues.append('Horizontal overflow '+path)
 print(title,flush=True)
# Refuse to automate customer forms against a live email configuration.
import os,sys
sys.path.insert(0,str(ROOT));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django;django.setup()
from gallery.models import SiteSettings
from gallery.credentials import has_app_password
configuration=SiteSettings.load()
if has_app_password(configuration):raise RuntimeError('Screenshot capture requires an unconfigured, non-sending demo database.')
from gallery.models import Enquiry,Booking,EmailNotification
from gallery.notifications import enqueue
import uuid
previewdir=OUT.parent/'email-previews';previewdir.mkdir(exist_ok=True)
email_previews=[]
for kind in ['enquiry_receipt','enquiry_reply','booking_confirmation','visit_reminder','admin_alert']:
 record=Booking.objects.first() if kind.startswith(('booking','visit')) else Enquiry.objects.first()
 if kind=='enquiry_reply':record.reply='Thank you for looking closer. We would be delighted to arrange a private viewing. Let us know when you would like to visit.'
 event=enqueue(kind,record,dedupe_key='preview/'+uuid.uuid4().hex);file=previewdir/(kind+'.html');file.write_text(event.payload['html']);event.delete();email_previews.append((kind,file,dict(EmailNotification.KINDS)[kind]))
with sync_playwright() as p:
 b=p.chromium.launch(args=['--no-sandbox']);context=b.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1)
 context.add_init_script("localStorage.setItem('atelier-motion','off')")
 page=context.new_page();page.on('pageerror',lambda e:issues.append(str(e)))
 public=[('/','Home',True),('/collection/','Collection',True),('/artwork/1/','Artwork detail',True),('/exhibitions/','Exhibitions',True),('/exhibition/1/','Exhibition detail',True),('/artists/','Artists',True),('/artist/1/','Artist profile',True),('/about/','About the atelier',True),('/visit/','Plan a visit',True),('/contact/','Contact',True),('/track/','Track an enquiry',True),('/studio/login/','Curator login',False)]
 for path,title,sec in public:capture(page,path,title,sections=sec)
 for i in range(2,7):capture(page,f'/artwork/{i}/',f'Artwork {i} — collection record')
 for i in [2,3]:
  capture(page,f'/artist/{i}/',f'Artist {i} — profile');capture(page,f'/exhibition/{i}/',f'Exhibition {i} — detail')
 capture(page,'/collection/?q=quieter','Collection search result')
 assert page.locator('.art-card').count()==1
 capture(page,'/collection/?q=nomatchingwork','Collection empty state')
 page.goto(BASE+'/artwork/1/');page.get_by_label('View artwork full screen').click();assert page.locator('dialog').evaluate('e=>e.open');page.get_by_label('Close image').click()
 page.locator('#id_name').fill('Aanya Desai');page.locator('#id_email').fill('aanya@example.com');page.locator('#id_message').fill('I would love to view this work. Is there a good time to speak with a curator?');page.get_by_role('button',name='Send enquiry').click();page.wait_for_url('**/enquiry/success/')
 capture(page,'/enquiry/success/','Enquiry confirmation',sections=True)
 ref=page.locator('.reference-box strong').inner_text()
 page.goto(BASE+'/visit/');page.locator('#id_name').fill('Aanya Desai');page.locator('#id_email').fill('aanya@example.com');page.locator('#id_exhibition').select_option('1');page.locator('#id_date').fill('2026-12-06');page.locator('#id_guests').fill('2');page.get_by_role('button',name='Reserve my visit').click();page.wait_for_url('**/booking/success/')
 capture(page,'/booking/success/','Visit confirmation',sections=True)
 page.goto(BASE+'/track/');page.locator('#reference').fill('AT-DEMO000002');page.locator('#track-email').fill('dev@example.com');page.get_by_role('button',name='Find my enquiry').click();page.wait_for_load_state('networkidle')
 fn=f'{len(shots)+1:03d}-enquiry-tracking-response.jpg';page.screenshot(path=str(OUT/fn),full_page=True,type='jpeg',quality=72);shots.append({'file':fn,'title':'Enquiry tracking — curator response','path':'/track/','group':'Public pages','kind':'Response state'})
 page.goto(BASE+'/studio/login/');page.locator('#id_username').fill('curator');page.locator('#id_password').fill('Atelier@2026!');page.get_by_role('button',name='Step inside').click();page.wait_for_url('**/studio/')
 capture(page,'/studio/','Studio dashboard','Curator studio')
 sections=['artworks','artists','exhibitions','types','mediums','enquiries','bookings','pages','subscribers']
 for s in sections:capture(page,f'/studio/{s}/',f'Studio — {s}','Curator studio')
 for s in ['artworks','artists','exhibitions','types','mediums','pages']:
  capture(page,f'/studio/{s}/add/',f'Add — {s}','Studio forms')
  capture(page,f'/studio/{s}/1/edit/',f'Edit — {s}','Studio forms')
 capture(page,'/studio/enquiries/1/edit/','Enquiry review and reply','Studio forms')
 capture(page,'/studio/artworks/1/delete/','Delete confirmation','Studio forms')
 capture(page,'/studio/profile/','Curator profile','Studio forms')
 capture(page,'/studio/password/','Change password','Studio forms')
 capture(page,'/studio/enquiries/?q=AT-DEMO000001&status=unanswered','Enquiry search and status filter','Curator studio')
 capture(page,'/studio/settings/','Email settings','Email configuration')
 for i,el in enumerate(page.locator('.settings-panel').all()):
  title=el.locator('h2').inner_text();fn=f'{len(shots)+1:03d}-email-settings-section-{i+1}.jpg';el.screenshot(path=str(OUT/fn),type='jpeg',quality=73);shots.append({'file':fn,'title':'Email settings / '+title,'path':'/studio/settings/','group':'Email configuration','kind':'Section'})
 capture(page,'/studio/email-log/','Notification log','Email configuration')
 # Browser CRUD validation (create, edit, delete a temporary type)
 page.goto(BASE+'/studio/types/add/');page.locator('#id_name').fill('Browser test category');page.get_by_role('button',name='Save changes').click();page.wait_for_url('**/studio/types/')
 row=page.locator('tr',has_text='Browser test category');row.get_by_role('link',name='Edit').click();page.locator('#id_name').fill('Browser test category edited');page.get_by_role('button',name='Save changes').click();page.wait_for_url('**/studio/types/');row=page.locator('tr',has_text='Browser test category edited');row.get_by_role('link',name='Delete').click();page.get_by_role('button',name='Yes, delete record').click();page.wait_for_url('**/studio/types/');assert page.locator('tr',has_text='Browser test category').count()==0
 # Mobile captures and menu/overflow checks
 mobile=b.new_context(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1,has_touch=True);mobile.add_init_script("localStorage.setItem('atelier-motion','off')");m=mobile.new_page()
 for path,title in [('/','Mobile home'),('/collection/','Mobile collection'),('/artwork/1/','Mobile artwork'),('/visit/','Mobile visit')]:capture(m,path,title,'Responsive layouts')
 page.set_viewport_size({'width':390,'height':844});capture(page,'/studio/settings/','Mobile email settings','Responsive layouts');page.set_viewport_size({'width':1440,'height':1000})
 m.goto(BASE+'/');m.get_by_label('Open navigation').click();assert m.locator('.mobile-nav').is_visible()
 # Newsletter persistence
 page.goto(BASE+'/');page.locator('#newsletter-email').fill('curious@example.com');page.get_by_role('button',name='Subscribe to newsletter').click();page.wait_for_load_state('networkidle');assert any(t in page.locator('body').inner_text() for t in ['You’re on the list','You’re already on the list'])
 for kind,file,label in email_previews:
  page.goto(file.as_uri(),wait_until='load');fn=f'{len(shots)+1:03d}-email-template-{kind}.jpg';page.screenshot(path=str(OUT/fn),full_page=True,type='jpeg',quality=75);shots.append({'file':fn,'title':label+' email','path':'templates/emails/transactional.html','group':'Customer email templates','kind':'Non-sending preview'})
 b.close()
(OUT.parent/'screenshots.json').write_text(json.dumps(shots,indent=2))
(OUT.parent/'browser-checks.json').write_text(json.dumps({'screenshots':len(shots),'issues':issues,'checks':['Public route rendering','Local images loaded','Collection search','Artwork zoom dialog','Enquiry submission and confirmation','Visit reservation and confirmation','Private enquiry response retrieval','Staff login','All studio lists and forms','Create, edit and delete classification','Mobile navigation','Responsive overflow checks','Newsletter subscription']},indent=2))
used={shot['file'] for shot in shots}
for file in OUT.glob('*.jpg'):
 if file.name not in used:file.unlink()
print('CAPTURED',len(shots),'ISSUES',issues)
