from django.urls import path
from . import views

app_name = "admin_portal"

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("login/", views.admin_login_view, name="login"),
    path("logout/", views.admin_logout_view, name="logout"),
    path("settings/", views.account_settings_view, name="settings"),
    
    # Reports
    path("reports/", views.reports_view, name="reports"),
    path("reports/<int:report_id>/", views.report_detail_view, name="report_detail"),
    
    # Categories
    path("categories/", views.categories_view, name="categories"),
    path("categories/create/", views.category_create_view, name="category_create"),
    path("categories/<int:category_id>/edit/", views.category_update_view, name="category_update"),
    path("categories/<int:category_id>/toggle/", views.category_toggle_view, name="category_toggle"),
    
    # Users
    path("users/", views.users_view, name="users"),
    path("users/<int:user_id>/", views.user_detail_view, name="user_detail"),
    
    # Analytics
    path("analytics/", views.analytics_view, name="analytics"),
    path("analytics/export/", views.export_analytics_view, name="export_analytics"),
    
    # Community Events
    path("events/", views.events_view, name="events"),
    path("events/create/", views.event_create_view, name="event_create"),
    path("events/<int:event_id>/edit/", views.event_update_view, name="event_update"),
    path("events/<int:event_id>/delete/", views.event_delete_view, name="event_delete"),
]