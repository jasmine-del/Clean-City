from django.urls import path
from . import views


urlpatterns = [

    # Home
    path(
        "",
        views.home_view,
        name="home"
    ),

    # Authentication
    path(
        "register/",
        views.register_view,
        name="register"
    ),

    path(
        "register/verify/",
        views.verify_email_view,
        name="verify_email"
    ),

    path(
        "register/resend/",
        views.resend_otp_view,
        name="resend_otp"
    ),

    path(
        "login/",
        views.login_view,
        name="login"
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout"
    ),

    # Profile
    path(
        "profile/",
        views.profile_view,
        name="profile"
    ),

    path(
        "profile/change-password/",
        views.change_password_view,
        name="change_password"
    ),

    # Password reset
    path(
        "password-reset/",
        views.password_reset_view,
        name="password_reset"
    ),

    path(
        "password-reset/sent/",
        views.password_reset_done_view,
        name="password_reset_done"
    ),

    path(
        "password-reset/complete/",
        views.password_reset_complete_view,
        name="password_reset_complete"
    ),

    path(
        "password-reset/<uidb64>/<token>/",
        views.password_reset_confirm_view,
        name="password_reset_confirm"
    ),

    # Reports
    path(
        "reports/",
        views.report_list_view,
        name="report_list"
    ),

    path(
        "reports/new/",
        views.report_create_view,
        name="report_create"
    ),

    path(
        "reports/<int:pk>/",
        views.report_detail_view,
        name="report_detail"
    ),

    path(
        "reports/<int:pk>/delete/",
        views.report_delete_view,
        name="report_delete"
    ),

    path(
        "reports/<int:pk>/audio/",
        views.report_audio_view,
        name="report_audio"
    ),

    # Notifications
    path(
        "notifications/",
        views.notification_list_view,
        name="notification_list"
    ),

    path(
        "notifications/<int:pk>/open/",
        views.notification_open_view,
        name="notification_open"
    ),

    # Community events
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