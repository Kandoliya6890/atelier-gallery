from django.contrib import admin
from .models import *
for m in [Artist,ArtType,Medium,Artwork,Exhibition,Enquiry,Booking,Subscription,SitePage]:admin.site.register(m)
admin.site.site_header='ATELIER / administration'
