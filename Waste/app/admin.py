# accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Extra info", {"fields": ("full_name", "address", "phone_number")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Extra info", {"fields": ("email", "full_name", "address", "phone_number")}),)
    list_display = ("username", "full_name", "email", "phone_number", "is_staff")



from .models import WasteCategory, Report


@admin.register(WasteCategory)
class WasteCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_editable = ("is_active",)
    search_fields = ("name",)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "category", "status", "created_at")
    list_editable = ("status",)
    list_filter = ("status", "category", "created_at")
    search_fields = ("user__full_name", "user__email", "description")
    readonly_fields = ("user", "created_at", "updated_at")    