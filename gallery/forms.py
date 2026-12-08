from django import forms
from django.utils.timezone import localdate
from .models import *
class EnquiryForm(forms.ModelForm):
 class Meta:
  model=Enquiry;fields=['name','email','message'];widgets={'message':forms.Textarea(attrs={'rows':4,'placeholder':'Tell us what caught your eye…'}),'name':forms.TextInput(attrs={'placeholder':'Your name'}),'email':forms.EmailInput(attrs={'placeholder':'you@example.com'})}
class BookingForm(forms.ModelForm):
 class Meta:
  model=Booking;fields=['name','email','exhibition','date','guests'];widgets={'date':forms.DateInput(attrs={'type':'date'}),'name':forms.TextInput(attrs={'placeholder':'Your name'}),'email':forms.EmailInput(attrs={'placeholder':'you@example.com'})}
 def clean(self):
  data=super().clean();d=data.get('date');e=data.get('exhibition')
  if d and d<localdate(): self.add_error('date','Please choose today or a future date.')
  if d and d.weekday()==0: self.add_error('date','The gallery is closed on Mondays. Please choose another day.')
  if d and e and not e.start_date<=d<=e.end_date: self.add_error('date','Choose a date within the exhibition dates.')
  return data

class SiteSettingsForm(forms.ModelForm):
 app_password=forms.CharField(required=False,max_length=512,label='Gmail app password',strip=False,widget=forms.PasswordInput(render_value=False,attrs={'autocomplete':'new-password','placeholder':'Leave blank to keep the saved password'}),help_text='The 16-character app password from your Google Account. Write-only and encrypted before storage.')
 clear_app_password=forms.BooleanField(required=False,label='Remove the saved app password',help_text='This removes the database password, not a server environment variable.')
 class Meta:
  model=SiteSettings
  fields=['sender_email']
 def clean(self):
  data=super().clean();key=''.join(data.get('app_password','').split())
  data['app_password']=key
  if key and len(key)!=16:self.add_error('app_password','Gmail app passwords are 16 characters. Copy it again from your Google Account security settings.')
  if key and data.get('clear_app_password'):self.add_error('app_password','Choose either replacing or removing the password, not both.')
  if '\r' in str(data.get('sender_email','')) or '\n' in str(data.get('sender_email','')):self.add_error('sender_email','Line breaks are not allowed.')
  return data
 def save(self,commit=True):
  from .credentials import encrypt_secret
  obj=super().save(commit=False)
  if self.cleaned_data.get('clear_app_password'):obj.encrypted_app_password=''
  if self.cleaned_data.get('app_password'):obj.encrypted_app_password=encrypt_secret(self.cleaned_data['app_password'])
  if commit:obj.save()
  return obj

class TestEmailForm(forms.Form):
 recipient=forms.EmailField(label='Test recipient',help_text='Sending this test will send a real Gmail message to this address. Save your settings first.')
