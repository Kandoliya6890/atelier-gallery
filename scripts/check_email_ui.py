"""Browser check against an unconfigured demo only. Never uses a real Gmail password."""
from pathlib import Path
import os,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django;django.setup()
from gallery.models import SiteSettings
from playwright.sync_api import sync_playwright
cfg=SiteSettings.load()
assert not cfg.encrypted_app_password,'Run only against a fresh, unconfigured demo.'
original={f.name:getattr(cfg,f.name) for f in cfg._meta.fields if f.name not in ['singleton','updated']}
issues=[]
try:
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:issues.append(str(e)))
  page.goto('http://127.0.0.1:8000/studio/login/');page.locator('#id_username').fill('curator');page.locator('#id_password').fill('Atelier@2026!');page.get_by_role('button',name='Step inside').click();page.wait_for_url('**/studio/')
  page.goto('http://127.0.0.1:8000/studio/settings/');assert page.locator('#id_app_password').get_attribute('type')=='password';assert page.locator('#id_app_password').input_value()==''
  assert page.locator('#id_contact_email').count()==0;assert page.locator('#id_social-0-label').count()==0
  page.locator('#id_sender_email').fill('gallery@example.com');page.locator('#id_app_password').fill('abcdefghijklmnop');page.get_by_role('button',name='Save settings').click();page.wait_for_load_state('networkidle')
  assert 'Email settings saved' in page.inner_text('body')
  page.goto('http://127.0.0.1:8000/contact/');assert page.locator('a[href^="mailto:"]').count()==0
  page.goto('http://127.0.0.1:8000/studio/email-log/');assert page.title()=='Curator studio — ATELIER'
  page.set_viewport_size({'width':390,'height':844})
  for route in ['/studio/settings/','/studio/email-log/','/contact/']:
   page.goto('http://127.0.0.1:8000'+route,wait_until='networkidle')
   if page.evaluate('document.documentElement.scrollWidth>innerWidth+2'):issues.append('Overflow '+route)
  b.close()
finally:
 SiteSettings.objects.filter(pk=1).update(**original)
print('UI checks:',issues or 'passed; sample Gmail password removed')
assert not issues
