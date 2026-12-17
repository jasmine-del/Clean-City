from django.urls import path
from . import views

urlpatterns = [
    path("", views.home_view, name="home"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("profile/", views.profile_view, name="profile"),
    path("profile/change-password/", views.change_password_view, name="change_password"),

    path("password-reset/", views.password_reset_view, name="password_reset"),
    path("password-reset/sent/", views.password_reset_done_view, name="password_reset_done"),
    path("password-reset/complete/", views.password_reset_complete_view, name="password_reset_complete"),
    path("password-reset/<uidb64>/<token>/", views.password_reset_confirm_view, name="password_reset_confirm"),

    path("reports/", views.report_list_view, name="report_list"),
    path("reports/new/", views.report_create_view, name="report_create"),
    path("reports/<int:pk>/", views.report_detail_view, name="report_detail"),

    path("notifications/", views.notification_list_view, name="notification_list"),
    path("notifications/<int:pk>/open/", views.notification_open_view, name="notification_open"),
        # Community Events

    path(
        "community-events/",
        views.community_events_view,
        name="community_events"
    ),

    path(
        "community-events/<int:event_id>/join/",
        views.community_event_join_view,
        name="community_event_join"
    ),
]