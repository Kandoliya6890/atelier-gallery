import uuid
from django.db import models
from django.core.validators import MinValueValidator,MaxValueValidator

def reference(): return 'AT-'+uuid.uuid4().hex[:10].upper()
class Artist(models.Model):
 name=models.CharField(max_length=120)
 discipline=models.CharField(max_length=120)
 location=models.CharField(max_length=120)
 bio=models.TextField()
 image=models.CharField(max_length=500,default='/static/img/artist1.jpg',help_text='Local /static/img/ path or HTTPS image URL')
 def __str__(self): return self.name
class ArtType(models.Model):
 name=models.CharField(max_length=100,unique=True)
 def __str__(self): return self.name
class Medium(models.Model):
 name=models.CharField(max_length=100,unique=True)
 def __str__(self): return self.name
class Artwork(models.Model):
 title=models.CharField(max_length=180)
 artist=models.ForeignKey(Artist,on_delete=models.PROTECT,related_name='artworks')
 art_type=models.ForeignKey(ArtType,on_delete=models.PROTECT)
 medium=models.ForeignKey(Medium,on_delete=models.PROTECT)
 year=models.PositiveIntegerField(default=2026,validators=[MinValueValidator(1000),MaxValueValidator(2100)])
 dimensions=models.CharField(max_length=80,default='80 × 100 cm')
 price=models.DecimalField(max_digits=12,decimal_places=2,validators=[MinValueValidator(0)])
 image=models.CharField(max_length=500,default='/static/img/art1.jpg')
 description=models.TextField()
 available=models.BooleanField(default=True)
 featured=models.BooleanField(default=False)
 def __str__(self): return self.title
class Exhibition(models.Model):
 title=models.CharField(max_length=180)
 subtitle=models.CharField(max_length=200)
 start_date=models.DateField()
 end_date=models.DateField()
 location=models.CharField(max_length=180,default='The Main Gallery')
 description=models.TextField()
 image=models.CharField(max_length=500,default='/static/img/hero.jpg')
 artworks=models.ManyToManyField(Artwork,blank=True)
 def __str__(self): return self.title
 @property
 def status(self):
  from django.utils.timezone import localdate
  today=localdate()
  return 'Upcoming' if today<self.start_date else ('Past' if today>self.end_date else 'On view')
class Enquiry(models.Model):
 reference=models.CharField(max_length=20,default=reference,unique=True,editable=False)
 artwork=models.ForeignKey(Artwork,on_delete=models.SET_NULL,null=True,blank=True)
 name=models.CharField(max_length=120)
 email=models.EmailField()
 message=models.TextField()
 reply=models.TextField(blank=True)
 created=models.DateTimeField(auto_now_add=True)
 @property
 def status(self): return 'Answered' if self.reply else 'Awaiting reply'
 def __str__(self): return self.reference
class Booking(models.Model):
 reference=models.CharField(max_length=20,default=reference,unique=True,editable=False)
 name=models.CharField(max_length=120)
 email=models.EmailField()
 exhibition=models.ForeignKey(Exhibition,on_delete=models.PROTECT)
 date=models.DateField()
 guests=models.PositiveIntegerField(default=1,validators=[MinValueValidator(1),MaxValueValidator(8)])
 created=models.DateTimeField(auto_now_add=True)
 def __str__(self): return self.reference
class Subscription(models.Model):
 email=models.EmailField(unique=True)
 created=models.DateTimeField(auto_now_add=True)
 def __str__(self): return self.email
class SitePage(models.Model):
 key=models.SlugField(unique=True)
 title=models.CharField(max_length=180)
 content=models.TextField()
 def __str__(self): return self.title

class SiteSettings(models.Model):
 """Singleton email connection. Only the Gmail address and an encrypted app password are stored."""
 singleton=models.PositiveSmallIntegerField(primary_key=True,default=1,editable=False)
 sender_email=models.EmailField(help_text='The full Gmail address that owns the app password and sends the mail.')
 encrypted_app_password=models.TextField(blank=True,editable=False)
 updated=models.DateTimeField(auto_now=True)
 def save(self,*args,**kwargs):
  self.pk=1
  return super().save(*args,**kwargs)
 @classmethod
 def load(cls): return cls.objects.get_or_create(pk=1)[0]
 def __str__(self): return 'Email settings'

class EmailNotification(models.Model):
 KINDS=[('enquiry_receipt','Enquiry received'),('enquiry_reply','Curator reply'),('booking_confirmation','Visit confirmation'),('visit_reminder','Visit reminder'),('admin_alert','Admin alert'),('test','Test email')]
 STATUSES=[('pending','Queued'),('processing','Sending'),('accepted','Sent'),('failed','Needs attention'),('skipped','Not sent')]
 token=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
 dedupe_key=models.CharField(max_length=200,unique=True)
 kind=models.CharField(max_length=40,choices=KINDS)
 recipient=models.EmailField()
 subject=models.CharField(max_length=250)
 payload=models.JSONField(default=dict,editable=False)
 enquiry=models.ForeignKey(Enquiry,on_delete=models.SET_NULL,null=True,blank=True)
 booking=models.ForeignKey(Booking,on_delete=models.SET_NULL,null=True,blank=True)
 visit_date=models.DateField(null=True,blank=True)
 status=models.CharField(max_length=15,choices=STATUSES,default='pending')
 attempts=models.PositiveSmallIntegerField(default=0)
 next_attempt_at=models.DateTimeField(null=True,blank=True)
 first_attempt_at=models.DateTimeField(null=True,blank=True)
 processing_at=models.DateTimeField(null=True,blank=True)
 accepted_at=models.DateTimeField(null=True,blank=True)
 provider_id=models.CharField(max_length=150,blank=True)
 last_error=models.CharField(max_length=500,blank=True)
 created=models.DateTimeField(auto_now_add=True)
 class Meta: ordering=['-created'];indexes=[models.Index(fields=['status','next_attempt_at'])]
 def __str__(self): return f'{self.get_kind_display()} / {self.status}'
