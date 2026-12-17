import csv
from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages
from django.db.models import Q, Count
from django.db.models.functions import TruncDate
from django.db import IntegrityError, transaction
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.http import HttpResponse

from app.models import User, Report, WasteCategory, CommunityEvent
from .forms import AdminLoginForm, AdminCategoryForm, AdminReportForm, AdminProfileForm, AdminEventForm
from .decorators import admin_required


def admin_login_view(request):

    if (
        request.user.is_authenticated
        and request.user.is_active
        and request.user.is_staff
    ):
        return redirect("admin_portal:dashboard")

    form = AdminLoginForm(
        request,
        data=request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():

        login(request, form.get_user())

        return redirect("admin_portal:dashboard")

    return render(
        request,
        "admin_login.html",
        {"form": form}
    )


@require_POST
@admin_required
def admin_logout_view(request):

    logout(request)

    return redirect("admin_portal:login")


@admin_required
def dashboard_view(request):

    total_reports = Report.objects.count()

    pending_reports = Report.objects.filter(
        status=Report.Status.PENDING
    ).count()

    accepted_reports = Report.objects.filter(
        status=Report.Status.ACCEPTED
    ).count()

    in_progress_reports = Report.objects.filter(
        status=Report.Status.IN_PROGRESS
    ).count()

    resolved_reports = Report.objects.filter(
        status=Report.Status.RESOLVED
    ).count()

    rejected_reports = Report.objects.filter(
        status=Report.Status.REJECTED
    ).count()

    resolution_rate = round(
        (resolved_reports / total_reports) * 100, 1
    ) if total_reports else 0

    # Reports submitted during the last 7 days

    today = timezone.localdate()
    start_date = today - timedelta(days=6)

    weekly_reports = (
        Report.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today
        )
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("id"))
        .order_by("day")
    )

    report_counts = {
        item["day"]: item["total"]
        for item in weekly_reports
    }

    chart_labels = []
    chart_data = []

    for i in range(7):

        date = start_date + timedelta(days=i)

        chart_labels.append(date.strftime("%a"))

        chart_data.append(
            report_counts.get(date, 0)
        )

    # Waste category distribution

    categories = WasteCategory.objects.annotate(
        report_count=Count("reports")
    ).order_by("-report_count")

    category_labels = [
        category.name for category in categories
    ]

    category_data = [
        category.report_count for category in categories
    ]

    context = {
        "total_users": User.objects.filter(
            is_staff=False
        ).count(),

        "total_reports": total_reports,
        "pending_reports": pending_reports,
        "accepted_reports": accepted_reports,
        "in_progress_reports": in_progress_reports,
        "resolved_reports": resolved_reports,
        "rejected_reports": rejected_reports,

        "resolution_rate": resolution_rate,

        "total_categories": WasteCategory.objects.filter(
            is_active=True
        ).count(),

        "recent_reports": Report.objects.select_related(
            "user", "category"
        ).order_by("-created_at")[:5],

        "chart_labels": chart_labels,
        "chart_data": chart_data,

        "category_labels": category_labels,
        "category_data": category_data,
    }

    return render(
        request,
        "admin_dashboard.html",
        context
    )

    context = {
        "total_users": User.objects.filter(
            is_staff=False
        ).count(),

        "total_reports": Report.objects.count(),

        "pending_reports": Report.objects.filter(
            status=Report.Status.PENDING
        ).count(),

        "accepted_reports": Report.objects.filter(
            status=Report.Status.ACCEPTED
        ).count(),

        "in_progress_reports": Report.objects.filter(
            status=Report.Status.IN_PROGRESS
        ).count(),

        "resolved_reports": Report.objects.filter(
            status=Report.Status.RESOLVED
        ).count(),

        "rejected_reports": Report.objects.filter(
            status=Report.Status.REJECTED
        ).count(),

        "total_categories": WasteCategory.objects.filter(
            is_active=True
        ).count(),

        "recent_reports": Report.objects.select_related(
            "user", "category"
        ).order_by("-created_at")[:5],
    }

    return render(
        request,
        "admin_dashboard.html",
        context
    )

@admin_required
def account_settings_view(request):

    profile_form = AdminProfileForm(
        instance=request.user
    )

    password_form = PasswordChangeForm(
        request.user
    )

    if request.method == "POST":

        if request.POST.get("action") == "update_profile":

            profile_form = AdminProfileForm(
                request.POST,
                instance=request.user
            )

            if profile_form.is_valid():

                profile_form.save()

                messages.success(
                    request,
                    "Profile updated successfully."
                )

                return redirect("admin_portal:settings")


        elif request.POST.get("action") == "change_password":

            password_form = PasswordChangeForm(
                request.user,
                request.POST
            )

            if password_form.is_valid():

                user = password_form.save()

                update_session_auth_hash(
                    request,
                    user
                )

                messages.success(
                    request,
                    "Password changed successfully."
                )

                return redirect("admin_portal:settings")


    context = {

        "profile_form": profile_form,

        "password_form": password_form,

    }

    return render(
        request,
        "admin_settings.html",
        context
    )    

@admin_required
def reports_view(request):

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    category = request.GET.get("category", "")
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")

    reports = Report.objects.select_related(
        "user", "category"
    ).order_by("-created_at")

    # Search reports

    if search:

        query = (
            Q(user__full_name__icontains=search) |
            Q(user__username__icontains=search) |
            Q(user__email__icontains=search) |
            Q(description__icontains=search) |
            Q(category__name__icontains=search)
        )

        report_id = search.lstrip("#")

        if report_id.isdigit() and len(report_id) <= 18:
            query |= Q(id=int(report_id))

        reports = reports.filter(query)

    # Filter by status

    if status in Report.Status.values:
        reports = reports.filter(status=status)

    # Filter by category

    if category.isdigit() and len(category) <= 18:
        reports = reports.filter(category_id=int(category))

    # Filter by date

    try:
        start_date = parse_date(date_from)
    except ValueError:
        start_date = None

    try:
        end_date = parse_date(date_to)
    except ValueError:
        end_date = None

    if start_date:
        reports = reports.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        reports = reports.filter(
            created_at__date__lte=end_date
        )

    # Pagination

    paginator = Paginator(reports, 10)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)

    # Preserve filters during pagination

    params = request.GET.copy()
    params.pop("page", None)

    context = {

        "page_obj": page_obj,

        "categories": WasteCategory.objects.all(),

        "statuses": Report.Status.choices,

        "search": search,

        "selected_status": status,

        "selected_category": category,

        "date_from": date_from,

        "date_to": date_to,

        "query_string": params.urlencode(),

        "total_reports": Report.objects.count(),

        "pending_reports": Report.objects.filter(
            status=Report.Status.PENDING
        ).count(),

        "in_progress_reports": Report.objects.filter(
            status=Report.Status.IN_PROGRESS
        ).count(),

        "resolved_reports": Report.objects.filter(
            status=Report.Status.RESOLVED
        ).count(),

    }

    return render(
        request,
        "admin_reports.html",
        context
    )    

@admin_required
def report_detail_view(request, report_id):

    report = get_object_or_404(

        Report.objects.select_related(
            "user", "category"
        ),

        pk=report_id

    )

    if request.method == "POST":

        form = AdminReportForm(
            request.POST,
            request.FILES,
            instance=report
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Report updated successfully."
            )

            return redirect(
                "admin_portal:report_detail",
                report_id=report.id
            )

    else:

        form = AdminReportForm(instance=report)

    context = {
        "report": report,
        "form": form,
    }

    return render(
        request,
        "admin_report_detail.html",
        context
    )    

@admin_required
def categories_view(request):

    return render_categories(
        request,
        AdminCategoryForm()
    )


def render_categories(request, form, editing_category=None):

    search = request.GET.get("search", "").strip()

    status = request.GET.get("status", "")

    categories = WasteCategory.objects.annotate(
        report_count=Count("reports")
    ).order_by("name")

    # Search categories

    if search:
        categories = categories.filter(
            name__icontains=search
        )

    # Filter by status

    if status == "active":

        categories = categories.filter(
            is_active=True
        )

    elif status == "inactive":

        categories = categories.filter(
            is_active=False
        )

    # Pagination

    paginator = Paginator(categories, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    params = request.GET.copy()
    params.pop("page", None)

    context = {

        "page_obj": page_obj,

        "search": search,

        "selected_status": status,

        "query_string": params.urlencode(),

        "total_categories": WasteCategory.objects.count(),

        "active_categories": WasteCategory.objects.filter(
            is_active=True
        ).count(),

        "inactive_categories": WasteCategory.objects.filter(
            is_active=False
        ).count(),

        "form": form,

        "editing_category": editing_category,

        "open_modal": form.is_bound or editing_category is not None,

    }

    return render(
        request,
        "admin_categories.html",
        context
    )    

@admin_required
@require_POST
def category_create_view(request):

    form = AdminCategoryForm(request.POST)

    if form.is_valid():

        try:

            with transaction.atomic():
                form.save()

        except IntegrityError:

            form.add_error(
                "name",
                "This category already exists."
            )

        else:

            messages.success(
                request,
                "Waste category created successfully."
            )

            return redirect("admin_portal:categories")

    return render_categories(request, form)


@admin_required
def category_update_view(request, category_id):

    category = get_object_or_404(
        WasteCategory,
        pk=category_id
    )

    if request.method == "POST":

        form = AdminCategoryForm(
            request.POST,
            instance=category
        )

        if form.is_valid():

            try:

                with transaction.atomic():
                    form.save()

            except IntegrityError:

                form.add_error(
                    "name",
                    "This category already exists."
                )

            else:

                messages.success(
                    request,
                    "Waste category updated successfully."
                )

                return redirect("admin_portal:categories")

    else:

        form = AdminCategoryForm(
            instance=category
        )

    return render_categories(
        request,
        form,
        editing_category=category
    )    


@admin_required
@require_POST
def category_toggle_view(request, category_id):

    category = get_object_or_404(
        WasteCategory,
        pk=category_id
    )

    action = request.POST.get("action")

    if action not in ["activate", "deactivate"]:

        messages.error(
            request,
            "Invalid category action."
        )

        return redirect("admin_portal:categories")

    category.is_active = action == "activate"

    category.save(
        update_fields=["is_active"]
    )

    status = "activated" if category.is_active else "deactivated"

    messages.success(
        request,
        f"{category.name} has been {status} successfully."
    )

    return redirect("admin_portal:categories")


@admin_required
def users_view(request):

    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")

    # Only citizen accounts

    citizens = User.objects.filter(
        is_staff=False,
        is_superuser=False
    )

    users = citizens.annotate(
        report_count=Count("reports")
    ).order_by("-date_joined")

    # Search citizens

    if search:

        users = users.filter(
            Q(full_name__icontains=search) |
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(phone_number__icontains=search) |
            Q(address__icontains=search)
        )

    # Account status filter

    if status == "active":

        users = users.filter(is_active=True)

    elif status == "inactive":

        users = users.filter(is_active=False)

    # Pagination

    paginator = Paginator(users, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    params = request.GET.copy()
    params.pop("page", None)

    context = {

        "page_obj": page_obj,

        "search": search,

        "selected_status": status,

        "query_string": params.urlencode(),

        "total_users": citizens.count(),

        "active_users": citizens.filter(
            is_active=True
        ).count(),

        "inactive_users": citizens.filter(
            is_active=False
        ).count(),

    }

    return render(
        request,
        "admin_users.html",
        context
    )    

@admin_required
def user_detail_view(request, user_id):

    citizen = get_object_or_404(
        User,
        pk=user_id,
        is_staff=False,
        is_superuser=False
    )

    reports = Report.objects.filter(
        user=citizen
    ).select_related("category").order_by("-created_at")

    # Filter reporting history

    status = request.GET.get("status", "")

    filtered_reports = reports

    if status in Report.Status.values:

        filtered_reports = reports.filter(
            status=status
        )

    # Pagination

    paginator = Paginator(filtered_reports, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    params = request.GET.copy()
    params.pop("page", None)

    context = {

        "citizen": citizen,

        "page_obj": page_obj,

        "statuses": Report.Status.choices,

        "selected_status": status,

        "query_string": params.urlencode(),

        "total_reports": reports.count(),

        "pending_reports": reports.filter(
            status=Report.Status.PENDING
        ).count(),

        "accepted_reports": reports.filter(
            status=Report.Status.ACCEPTED
        ).count(),

        "in_progress_reports": reports.filter(
            status=Report.Status.IN_PROGRESS
        ).count(),

        "resolved_reports": reports.filter(
            status=Report.Status.RESOLVED
        ).count(),

        "rejected_reports": reports.filter(
            status=Report.Status.REJECTED
        ).count(),

    }

    return render(
        request,
        "admin_user_detail.html",
        context
    )   
    


def get_analytics_reports(request):

    today = timezone.localdate()

    default_start = today - timedelta(days=29)

    try:
        date_from = parse_date(
            request.GET.get("date_from", "")
        ) or default_start

    except ValueError:
        date_from = default_start

    try:
        date_to = parse_date(
            request.GET.get("date_to", "")
        ) or today

    except ValueError:
        date_to = today

    date_to = min(date_to, today)

    # Validate date range

    if date_from > date_to:

        date_from = date_to - timedelta(days=29)

    # Limit daily analytics to one year

    if (date_to - date_from).days > 365:

        date_from = date_to - timedelta(days=365)

    category = request.GET.get("category", "")

    reports = Report.objects.filter(

        created_at__date__gte=date_from,
        created_at__date__lte=date_to

    )

    if category.isdigit() and len(category) <= 18:

        reports = reports.filter(
            category_id=int(category)
        )

    else:
        category = ""

    return reports, date_from, date_to, category  


@admin_required
def analytics_view(request):

    reports, date_from, date_to, category = (
        get_analytics_reports(request)
    )

    # Report Statistics

    stats = reports.aggregate(

        total=Count("id"),

        pending=Count(
            "id",
            filter=Q(status=Report.Status.PENDING)
        ),

        accepted=Count(
            "id",
            filter=Q(status=Report.Status.ACCEPTED)
        ),

        in_progress=Count(
            "id",
            filter=Q(status=Report.Status.IN_PROGRESS)
        ),

        resolved=Count(
            "id",
            filter=Q(status=Report.Status.RESOLVED)
        ),

        rejected=Count(
            "id",
            filter=Q(status=Report.Status.REJECTED)
        ),

        reporting_citizens=Count(
            "user",
            distinct=True,
            filter=Q(
                user__is_staff=False,
                user__is_superuser=False
            )
        ),

    )

    total_reports = stats["total"]

    resolution_rate = round(
        stats["resolved"] / total_reports * 100, 1
    ) if total_reports else 0

    # Daily Reporting Trends

    daily_reports = (

        reports.annotate(
            day=TruncDate("created_at")
        )

        .values("day")

        .annotate(total=Count("id"))

        .order_by("day")

    )

    daily_counts = {

        item["day"]: item["total"]

        for item in daily_reports

    }

    trend_labels = []
    trend_data = []

    number_of_days = (date_to - date_from).days + 1

    for i in range(number_of_days):

        current_date = date_from + timedelta(days=i)

        trend_labels.append(
            current_date.strftime("%b %d, %Y")
        )

        trend_data.append(
            daily_counts.get(current_date, 0)
        )

    # Status Distribution

    status_labels = [
        "Pending",
        "Accepted",
        "In Progress",
        "Resolved",
        "Rejected",
    ]

    status_data = [
        stats["pending"],
        stats["accepted"],
        stats["in_progress"],
        stats["resolved"],
        stats["rejected"],
    ]

    # Category Distribution

    category_distribution = list(

        reports.values("category__name")

        .annotate(total=Count("id"))

        .order_by("-total")

    )

    category_labels = [

        item["category__name"]

        for item in category_distribution

    ]

    category_data = [

        item["total"]

        for item in category_distribution

    ]

    # Top Reporting Citizens

    top_citizens = (

        reports.filter(
            user__is_staff=False,
            user__is_superuser=False
        )

        .values(
            "user__id",
            "user__full_name",
            "user__username",
            "user__email"
        )

        .annotate(

            total_reports=Count("id"),

            resolved_reports=Count(
                "id",
                filter=Q(
                    status=Report.Status.RESOLVED
                )
            )

        )

        .order_by("-total_reports", "user__id")[:10]

    )

    context = {

        "stats": stats,

        "resolution_rate": resolution_rate,

        "date_from": date_from,
        "date_to": date_to,

        "categories": WasteCategory.objects.all(),

        "selected_category": category,

        "trend_labels": trend_labels,
        "trend_data": trend_data,

        "status_labels": status_labels,
        "status_data": status_data,

        "category_labels": category_labels,
        "category_data": category_data,

        "category_distribution": category_distribution,

        "top_citizens": top_citizens,

    }

    return render(
        request,
        "admin_analytics.html",
        context
    )      

def safe_csv_value(value):

    if value is None:
        return ""

    value = str(value)

    # Prevent spreadsheet formula injection

    if value.lstrip().startswith(
        ("=", "+", "-", "@")
    ) or value.startswith(("\t", "\r", "\n")):

        return "'" + value

    return value


@admin_required
def export_analytics_view(request):

    reports, date_from, date_to, category = (
        get_analytics_reports(request)
    )

    reports = reports.select_related(
        "user",
        "category"
    ).order_by("-created_at")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    filename = (
        f"cleancity_reports_{date_from}_{date_to}.csv"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    response.write("\ufeff")

    writer = csv.writer(response)

    writer.writerow([

        "Report ID",
        "Reported By",
        "Waste Category",
        "Description",
        "Status",
        "Latitude",
        "Longitude",
        "Admin Remarks",
        "Submitted Date",

    ])

    for report in reports.iterator():

        writer.writerow([

            report.id,

            safe_csv_value(
                report.user.full_name or report.user.username
            ),

            safe_csv_value(report.category.name),

            safe_csv_value(report.description),

            report.get_status_display(),

            report.latitude,

            report.longitude,

            safe_csv_value(report.admin_remarks),

            timezone.localtime(
                report.created_at
            ).strftime("%Y-%m-%d %H:%M"),

        ])

    return response 


@admin_required
def events_view(request):

    today = timezone.localdate()
    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")

    events = CommunityEvent.objects.all()

    if search:
        events = events.filter(
            Q(title__icontains=search) |
            Q(place_name__icontains=search)
        )

    if status == "upcoming":
        events = events.filter(event_date__gt=today)

    elif status == "ongoing":
        events = events.filter(event_date=today)

    elif status == "completed":
        events = events.filter(event_date__lt=today)

    paginator = Paginator(events, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "search": search,
        "selected_status": status,
        "query_string": params.urlencode(),

        "total_events": CommunityEvent.objects.count(),

        "upcoming_events": CommunityEvent.objects.filter(
            event_date__gt=today
        ).count(),

        "ongoing_events": CommunityEvent.objects.filter(
            event_date=today
        ).count(),

        "completed_events": CommunityEvent.objects.filter(
            event_date__lt=today
        ).count(),
    }

    return render(request, "admin_events.html", context)


@admin_required
def event_create_view(request):

    if request.method == "POST":

        form = AdminEventForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Community event published successfully."
            )

            return redirect("admin_portal:events")

    else:
        form = AdminEventForm()

    return render(
        request,
        "admin_event_form.html",
        {
            "form": form,
            "page_title": "Create Event",
            "editing": False,
        }
    )


@admin_required
def event_update_view(request, event_id):

    event = get_object_or_404(
        CommunityEvent, pk=event_id
    )

    if request.method == "POST":

        form = AdminEventForm(
            request.POST,
            request.FILES,
            instance=event
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Community event updated successfully."
            )

            return redirect("admin_portal:events")

    else:
        form = AdminEventForm(instance=event)

    return render(
        request,
        "admin_event_form.html",
        {
            "form": form,
            "event": event,
            "page_title": "Edit Event",
            "editing": True,
        }
    )


@admin_required
@require_POST
def event_delete_view(request, event_id):

    event = get_object_or_404(
        CommunityEvent, pk=event_id
    )

    event.delete()

    messages.success(
        request,
        "Community event deleted successfully."
    )

    return redirect("admin_portal:events")       