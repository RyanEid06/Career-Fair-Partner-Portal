from django.urls import path

from . import admin_views as admin
from . import auth_views as a
from . import booking_views as booking
from . import map_views as maps

urlpatterns = [
    path("api/auth/session/", a.auth_session),
    path("api/auth/login/", a.demo_login),
    path("api/auth/email/", a.request_email),
    path("api/auth/verify/", a.verify_email),
    path("api/auth/logout/", a.sign_out),
    path("api/auth/entra/", a.entra_start),
    path("api/auth/entra/callback/", a.entra_callback),
    path("demo-mail/", a.demo_mail),
]


urlpatterns += [
    path("api/health/", maps.health),
    path("api/fairs/", maps.fairs),
    path("api/fairs/<int:pk>/", maps.fair_detail),
    path("api/fairs/<int:pk>/booths/", maps.booths),
    path("api/booths/<int:pk>/", maps.booth_detail),
    path("api/booths/<int:pk>/photos/", maps.photo_collection),
    path("api/photos/<int:pk>/", maps.photo_detail),
    path("api/photos/<int:pk>/image/", maps.photo_image),
    path("api/bookings/", booking.booking_collection),
    path("api/bookings/reserve/", booking.reserve),
    path("api/bookings/<int:pk>/", booking.booking_detail),
    path("api/bookings/<int:pk>/decision/", booking.decision),
    path("api/companies/", admin.companies),
    path("api/companies/<int:pk>/", admin.company_detail),
    path("api/invitations/", admin.invitations),
    path("api/invitations/<int:pk>/", admin.invitation_detail),
    path("api/audit/", admin.audit_events),
    path("api/dashboard/", admin.dashboard),
]
