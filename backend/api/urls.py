from django.urls import path

from . import views

# `sessions/join/` va antes de `sessions/<id>/` para que "join" no se lea como un id.
urlpatterns = [
    path("me/", views.me),
    path("sessions/", views.sessions),
    path("sessions/join/", views.join_session),
    path("sessions/<str:session_id>/", views.session_detail),
    path("sessions/<str:session_id>/moves/", views.session_moves),
    path("sessions/<str:session_id>/actions/", views.session_actions),
]
