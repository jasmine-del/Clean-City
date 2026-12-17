from django.contrib.admin.views.decorators import staff_member_required


def admin_required(view_func):

    return staff_member_required(
        view_func,
        login_url="admin_portal:login"
    )