from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from gallery.models import *
from datetime import date
import os
class Command(BaseCommand):
 help='Create idempotent fictional gallery sample data and an optional local staff account.'
 def handle(self,*args,**kwargs):
  types=[ArtType.objects.get_or_create(name=n)[0] for n in ['Painting','Mixed media','Works on paper']]
  mediums=[Medium.objects.get_or_create(name=n)[0] for n in ['Oil on canvas','Acrylic on canvas','Mixed media on linen','Archival pigment print']]
  artists=[]
  for name,discipline,location,bio,img in [
   ('Mira Shah','Painting & mark-making','Ahmedabad','Mira’s practice begins with a feeling rather than an image. Working between abstraction and memory, she layers pigment, texture, and moments of quiet into works that ask the viewer to slow down. Her process is intuitive, attentive, and always open to the unexpected.','artist1'),
   ('Arjun Mehta','Mixed media & abstraction','Mumbai','Arjun explores the meeting point of structure and spontaneity. His practice draws from the rhythm of the city: its shifting surfaces, overlooked patterns, and the stories held between them. Each work is a record of looking, erasing, and looking again.','artist2'),
   ('Kabir Rao','Contemporary painting','Jaipur','Kabir’s work is a conversation with the natural world. Drawing on botanical forms and the colours of his childhood, his paintings offer an invitation to find wonder in familiar things. He works slowly, allowing each canvas to find its own balance.','artist3')]:
   a,_=Artist.objects.get_or_create(name=name,defaults=dict(discipline=discipline,location=location,bio=bio,image=f'/static/img/{img}.jpg'));artists.append(a)
  works=[]
  data=[('A quieter kind of chaos',0,1,1,48000,'art1',True),('Somewhere, in between',1,0,0,62000,'art2',True),('The shape of remembering',2,0,0,39500,'art3',True),('Where the light settles',0,2,3,24000,'art4',False),('Notes from another morning',1,1,2,56000,'art5',False),('Everything is becoming',2,0,1,75000,'art6',False)]
  for i,(title,ai,ti,mi,price,img,featured) in enumerate(data):
   w,_=Artwork.objects.get_or_create(title=title,defaults=dict(artist=artists[ai],art_type=types[ti],medium=mediums[mi],price=price,image=f'/static/img/{img}.jpg',featured=featured,year=2026,dimensions=['80 × 100 cm','100 × 120 cm','60 × 80 cm'][i%3],description='A study in the space between the seen and the felt. Layers of colour and gesture build a quietly expressive surface, inviting a different reading with every encounter. An original piece selected for its distinctive point of view.'));works.append(w)
  shows=[('Nature, unravelled','The wild, the delicate, and everything that grows between.',date(2026,11,14),date(2026,12,27),'hero'),('A language of colour','Three artists. Infinite ways of making yourself understood.',date(2027,1,9),date(2027,2,21),'art2'),('The spaces between','An archive of moments that asked us to pause.',date(2026,8,1),date(2026,10,18),'gallery')]
  for i,(title,sub,start,end,img) in enumerate(shows):
   e,_=Exhibition.objects.get_or_create(title=title,defaults=dict(subtitle=sub,start_date=start,end_date=end,location=['The Main Gallery','The Project Room','The Main Gallery'][i],image=f'/static/img/{img}.jpg',description='An invitation to rediscover the extraordinary in the everyday. This exhibition brings together distinct artistic voices exploring texture, memory, and the living world. Across painting and mixed media, the works reveal the invisible threads that connect our inner landscapes with the world around us.'))
   e.artworks.set(works[:3] if i==0 else works[3:])
  SitePage.objects.get_or_create(key='about',defaults={'title':'Art belongs to everyone.','content':'Atelier is an independent gallery and a meeting place for curious minds. Founded in 2021, we bring together artists whose work challenges, delights, and quietly changes the way we see. We believe a gallery should feel less like an institution and more like the beginning of a conversation.'})
  SitePage.objects.get_or_create(key='contact',defaults={'title':'Find the atelier','content':'Atelier House, Kalawad Road, Rajkot, Gujarat 360005, India. This is a fictional demonstration location.'})
  Enquiry.objects.get_or_create(reference='AT-DEMO000001',defaults={'artwork':works[0],'name':'Riya Patel','email':'riya@example.com','message':'I would love to arrange a private viewing of this work. Could you tell me more about the piece?'})
  Enquiry.objects.get_or_create(reference='AT-DEMO000002',defaults={'artwork':works[1],'name':'Dev Joshi','email':'dev@example.com','message':'Is this work available to view during the weekend?','reply':'Absolutely. The work is on display in our main gallery. Please reserve a free visit and we’ll be happy to introduce you to it.'})
  if os.environ.get('DEMO_ADMIN_PASSWORD'):
   user,created=get_user_model().objects.get_or_create(username='curator',defaults={'is_staff':True,'is_superuser':True,'email':'curator@example.com'})
   if created:user.set_password(os.environ['DEMO_ADMIN_PASSWORD']);user.save()
  self.stdout.write(self.style.SUCCESS('Sample collection ready. All artist identities, prices and descriptions are fictional demo content.'))
