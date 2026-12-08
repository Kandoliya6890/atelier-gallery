from django.shortcuts import render,redirect,get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.forms import UserChangeForm,PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.forms import modelform_factory,EmailField
from django.core.exceptions import ValidationError
from .models import *
from .forms import *
from .notifications import enqueue,enqueue_reply,send_now,send_pending_for
from django.db import transaction
from django.views.decorators.debug import sensitive_post_parameters

def home(request):return render(request,'home.html',{'artworks':Artwork.objects.select_related('artist','medium').filter(featured=True)[:3],'exhibitions':Exhibition.objects.all()[:3],'artists':Artist.objects.all()[:3]})
def collection(request):
 works=Artwork.objects.select_related('artist','art_type','medium').all();q=request.GET.get('q','').strip();t=request.GET.get('type','');medium=request.GET.get('medium','')
 if q:works=works.filter(Q(title__icontains=q)|Q(artist__name__icontains=q))
 if t.isdigit():works=works.filter(art_type_id=t)
 if medium.isdigit():works=works.filter(medium_id=medium)
 sort=request.GET.get('sort','curated')
 if sort=='price-low':works=works.order_by('price')
 elif sort=='price-high':works=works.order_by('-price')
 return render(request,'collection.html',{'artworks':works,'types':ArtType.objects.all(),'mediums':Medium.objects.all(),'q':q,'active_type':t,'active_medium':medium,'sort':sort})
@transaction.atomic
def artwork(request,pk):
 work=get_object_or_404(Artwork,pk=pk);form=EnquiryForm(request.POST or None)
 if request.method=='POST' and form.is_valid():
  e=form.save(commit=False);e.artwork=work;e.save();enqueue('enquiry_receipt',e);transaction.on_commit(lambda e=e:send_pending_for(e));request.session['enquiry_ref']=e.reference;return redirect('enquiry_success')
 return render(request,'artwork.html',{'work':work,'form':form,'related':Artwork.objects.exclude(pk=pk)[:3]})
def exhibitions(request):return render(request,'exhibitions.html',{'exhibitions':Exhibition.objects.all()})
def exhibition(request,pk):return render(request,'exhibition.html',{'show':get_object_or_404(Exhibition,pk=pk)})
def artists(request):return render(request,'artists.html',{'artists':Artist.objects.all()})
def artist(request,pk):return render(request,'artist.html',{'artist':get_object_or_404(Artist,pk=pk)})
def about(request):return render(request,'about.html',{'page':SitePage.objects.filter(key='about').first()})
@transaction.atomic
def visit(request):
 form=BookingForm(request.POST or None,initial={'exhibition':request.GET.get('exhibition')});form.fields['exhibition'].queryset=Exhibition.objects.filter(end_date__gte=localdate())
 if request.method=='POST' and form.is_valid():
  b=form.save();enqueue('booking_confirmation',b);transaction.on_commit(lambda b=b:send_pending_for(b));request.session['booking_ref']=b.reference;return redirect('booking_success')
 return render(request,'visit.html',{'form':form,'page':SitePage.objects.filter(key='contact').first()})
@transaction.atomic
def contact(request):
 form=EnquiryForm(request.POST or None)
 if request.method=='POST' and form.is_valid():
  e=form.save();enqueue('enquiry_receipt',e);transaction.on_commit(lambda e=e:send_pending_for(e));request.session['enquiry_ref']=e.reference;return redirect('enquiry_success')
 return render(request,'contact.html',{'form':form,'page':SitePage.objects.filter(key='contact').first()})
def success(request,kind):
 ref=request.session.get(kind+'_ref');obj=(Booking if kind=='booking' else Enquiry).objects.filter(reference=ref).first() if ref else None
 notice=EmailNotification.objects.filter(booking=obj,kind='booking_confirmation').first() if obj and kind=='booking' else (EmailNotification.objects.filter(enquiry=obj,kind='enquiry_receipt').first() if obj else None)
 return render(request,'success.html',{'kind':kind,'record':obj,'email_notice':notice})
def track(request):
 result=None;searched=False
 if request.method=='POST':
  searched=True;result=Enquiry.objects.filter(reference=request.POST.get('reference','').strip().upper(),email__iexact=request.POST.get('email','').strip()).first()
 return render(request,'track.html',{'result':result,'searched':searched})
def subscribe(request):
 if request.method=='POST':
  try:
   email=EmailField().clean(request.POST.get('email',''));obj,new=Subscription.objects.get_or_create(email=email.lower());messages.success(request,'You’re on the list. Stay curious.' if new else 'You’re already on the list. Thank you!')
  except ValidationError:messages.error(request,'Please enter a valid email address.')
 return redirect('/#newsletter')

staff=user_passes_test(lambda u:u.is_active and u.is_staff,login_url='/studio/login/')
MODELS={'artworks':Artwork,'artists':Artist,'exhibitions':Exhibition,'types':ArtType,'mediums':Medium,'enquiries':Enquiry,'bookings':Booking,'pages':SitePage,'subscribers':Subscription}
FIELDS={'artworks':['title','artist','art_type','medium','year','dimensions','price','image','description','available','featured'],'artists':['name','discipline','location','bio','image'],'exhibitions':['title','subtitle','start_date','end_date','location','description','image','artworks'],'types':['name'],'mediums':['name'],'enquiries':['reply'],'pages':['key','title','content']}
@staff
def dashboard(request):
 return render(request,'dashboard.html',{'section':'','stats':[('Artworks',Artwork.objects.count()),('Artists',Artist.objects.count()),('Unanswered',Enquiry.objects.filter(reply='').count()),('Visits booked',Booking.objects.count()),('Art types',ArtType.objects.count()),('Answered',Enquiry.objects.exclude(reply='').count())],'recent':Enquiry.objects.order_by('-created')[:5],'exhibitions':Exhibition.objects.all()})
@staff
def studio_list(request,section):
 if section not in MODELS:return redirect('dashboard')
 model=MODELS[section];objects=model.objects.all().order_by('-pk');q=request.GET.get('q','').strip()
 if q:
  field='reference' if section in ['enquiries','bookings'] else ('email' if section=='subscribers' else ('name' if section in ['artists','types','mediums'] else 'title'))
  objects=objects.filter(**{field+'__icontains':q})
 status=request.GET.get('status','')
 if section=='enquiries' and status in ['answered','unanswered']:objects=objects.exclude(reply='') if status=='answered' else objects.filter(reply='')
 from django.core.paginator import Paginator
 page=Paginator(objects,12).get_page(request.GET.get('page'))
 return render(request,'studio_list.html',{'section':section,'title':dict((k,v) for k,v,n in __import__('gallery.context',fromlist=['site']).site(request)['studio_nav']).get(section,section.title()),'objects':page,'q':q,'status':status,'can_add':section in FIELDS and section!='enquiries'})
@staff
def studio_edit(request,section,pk=None):
 if section not in FIELDS:return redirect('studio_list',section=section)
 model=MODELS[section];obj=get_object_or_404(model,pk=pk) if pk else None
 if section=='enquiries' and not obj:return redirect('studio_list',section=section)
 Form=modelform_factory(model,fields=FIELDS[section],widgets={f:__import__('django.forms',fromlist=['DateInput']).DateInput(attrs={'type':'date'}) for f in ['start_date','end_date'] if f in FIELDS[section]})
 old_reply=obj.reply if section=='enquiries' else None
 form=Form(request.POST or None,instance=obj)
 if request.method=='POST' and form.is_valid():
  from django.db import transaction
  with transaction.atomic():
   saved=form.save()
   if section=='enquiries' and saved.reply.strip() and saved.reply!=old_reply:enqueue_reply(saved)
  messages.success(request,'Reply saved. See the email log for its notification status.' if section=='enquiries' else 'Changes saved to the collection.');return redirect('studio_list',section=section)
 return render(request,'studio_edit.html',{'section':section,'form':form,'object':obj,'title':('Reply to enquiry' if section=='enquiries' else ('Edit ' if pk else 'Add ')+str(model._meta.verbose_name))})
@staff
def studio_delete(request,section,pk):
 if section not in MODELS:return redirect('dashboard')
 obj=get_object_or_404(MODELS[section],pk=pk)
 if request.method=='POST':
  try:obj.delete();messages.success(request,'Record deleted.')
  except ProtectedError:messages.error(request,'This record is in use. Remove or reassign its linked records first.')
  return redirect('studio_list',section=section)
 return render(request,'studio_delete.html',{'section':section,'object':obj})
@staff
def profile(request):
 Form=modelform_factory(__import__('django.contrib.auth',fromlist=['get_user_model']).get_user_model(),fields=['first_name','last_name','email'])
 form=Form(request.POST or None,instance=request.user)
 if request.method=='POST' and form.is_valid():form.save();messages.success(request,'Profile updated.');return redirect('profile')
 return render(request,'studio_edit.html',{'section':'profile','form':form,'title':'Your profile'})
@staff
def password(request):
 form=PasswordChangeForm(request.user,request.POST or None)
 if request.method=='POST' and form.is_valid():user=form.save();update_session_auth_hash(request,user);messages.success(request,'Password updated.');return redirect('profile')
 return render(request,'studio_edit.html',{'section':'profile','form':form,'title':'Change password'})

@staff
@sensitive_post_parameters('app_password')
def email_settings(request):
 from django.http import HttpResponseForbidden
 from django.db import transaction
 from .credentials import has_app_password
 from .notifications import enqueue
 if not request.user.is_superuser:return HttpResponseForbidden('Only a superuser can manage email credentials.')
 cfg=SiteSettings.load();form=SiteSettingsForm(instance=cfg);test_form=TestEmailForm()
 if request.method=='POST' and request.POST.get('action')=='test':
  test_form=TestEmailForm(request.POST)
  if test_form.is_valid():
   if not has_app_password(cfg) or not cfg.sender_email:
    test_form.add_error(None,'Save the Gmail address and app password before requesting a test.')
   else:
    import uuid
    send_now(enqueue('test',recipient=test_form.cleaned_data['recipient'],dedupe_key='test/'+uuid.uuid4().hex))
    messages.success(request,'Test email sent. Check the email log for the Gmail result or an error.');return redirect('email_log')
 elif request.method=='POST':
  form=SiteSettingsForm(request.POST,instance=cfg)
  if form.is_valid():
   with transaction.atomic():form.save()
   messages.success(request,'Email settings saved. Your app password remains hidden.');return redirect('email_settings')
 # Only a credential-presence flag, never a password, is rendered.
 saved=SiteSettings.objects.get(pk=1)
 return render(request,'email_settings.html',{'section':'settings','form':form,'test_form':test_form,'password_configured':has_app_password(saved),'sending_enabled':bool(saved.sender_email) and has_app_password(saved)})

@staff
def email_log(request):
 from .notifications import can_retry
 from django.utils import timezone
 if request.method=='POST':
  event=get_object_or_404(EmailNotification,pk=request.POST.get('notification'))
  if can_retry(event):
   event.next_attempt_at=timezone.now();event.save(update_fields=['next_attempt_at']);messages.success(request,'Retry queued with the same idempotency key.')
  else:messages.error(request,'This record cannot be retried. Accepted and skipped emails are never replayed. For expired attempts, check your Gmail sent folder first.')
  return redirect('email_log')
 events=EmailNotification.objects.select_related('enquiry','booking').all();q=request.GET.get('q','').strip();status=request.GET.get('status','')
 if q:events=events.filter(Q(recipient__icontains=q)|Q(enquiry__reference__icontains=q)|Q(booking__reference__icontains=q))
 if status in dict(EmailNotification.STATUSES):events=events.filter(status=status)
 from django.core.paginator import Paginator
 page=Paginator(events,20).get_page(request.GET.get('page'))
 for event in page:event.retry_available=can_retry(event)
 return render(request,'email_log.html',{'section':'email-log','events':page,'q':q,'status':status,'statuses':EmailNotification.STATUSES,'mail_enabled':bool(SiteSettings.load().sender_email) and __import__('gallery.credentials',fromlist=['has_app_password']).has_app_password(SiteSettings.load()),'counts':{'queued':EmailNotification.objects.filter(status='pending').count(),'accepted':EmailNotification.objects.filter(status='accepted').count(),'failed':EmailNotification.objects.filter(status='failed').count()}})
