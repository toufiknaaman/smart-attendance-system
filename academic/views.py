from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from attendance.models import AttendanceRecord
from attendance.utils import make_signed_payload
from .forms import SessionForm
from .models import Course, Session

import qrcode
from io import BytesIO

def _is_teacher(user: User) -> bool:
    return user.is_authenticated and getattr(user, "role", "") == "TEACHER"

def _is_admin(user: User) -> bool:
    return user.is_authenticated and (getattr(user, "role", "") == "ADMIN" or user.is_superuser)


@login_required
def create_session(request):
    if not _is_teacher(request.user) and not _is_admin(request.user):
        messages.error(request, "Only teachers can create sessions.")
        return redirect("dashboard")

    if request.method == "POST":
        form = SessionForm(request.POST, user=request.user)
        if form.is_valid():
            session = form.save(commit=False)
            session.created_by = request.user
            session.save()
            messages.success(request, "Session created.")
            return redirect("session_detail", pk=session.pk)
    else:
        form = SessionForm(user=request.user)

    return render(request, "academic/create_session.html", {"form": form})


@login_required
def session_list(request):
    sessions = Session.objects.select_related("course", "course__teacher").all()

    if request.user.role == "TEACHER":
        sessions = sessions.filter(course__teacher=request.user)

    date_filter = request.GET.get("date")
    if date_filter:
        sessions = sessions.filter(date=date_filter)

    sessions = sessions.order_by("-date", "-start_time")

    paginator = Paginator(sessions, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "academic/session_list.html",
        {"page_obj": page_obj, "date_filter": date_filter},
    )


@login_required
def session_detail(request, pk: int):
    session = get_object_or_404(Session.objects.select_related("course", "course__teacher"), pk=pk)

    if request.user.role == "TEACHER" and session.course.teacher != request.user:
        messages.error(request, "You are not allowed to view this session.")
        return redirect("dashboard")

    attendance_records = (
        AttendanceRecord.objects.filter(session=session)
        .select_related("student")
        .order_by("student__username")
    )

    students = None
    # ✅ تحديث للحروف الكبيرة
    if request.user.role in ["TEACHER", "ADMIN"] or request.user.is_superuser:
        students = session.course.students.all().order_by("username")

    context = {
        "session": session,
        "attendance_records": attendance_records,
        "students": students,
    }
    return render(request, "academic/session_detail.html", context)


@login_required
def generate_qr(request, session_id: int):
    session = get_object_or_404(Session.objects.select_related("course"), pk=session_id)

    # ✅ تحديث للحروف الكبيرة
    if request.user.role == "TEACHER" and session.course.teacher != request.user:
        messages.error(request, "You are not allowed to generate this QR code.")
        return redirect("dashboard")

    issued_at = int(timezone.now().timestamp())

    payload, sig = make_signed_payload(
        {
            "sid": session.id,
            "tok": session.token,
            "iat": issued_at,
        }
    )

    attendance_url = request.build_absolute_uri(f"/attendance/qr/?p={payload}&s={sig}")

    img = qrcode.make(attendance_url)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return HttpResponse(buffer.getvalue(), content_type="image/png")


@login_required
def session_attendance_list(request, session_id: int):
    session = get_object_or_404(Session, pk=session_id)

    if request.user != session.course.teacher and not _is_admin(request.user):
        messages.error(request, "You are not allowed to view this attendance list.")
        return redirect("dashboard")

    attendances = AttendanceRecord.objects.filter(session=session).select_related("student").all()
    return render(
        request,
        "academic/session_attendance_list.html",
        {"session": session, "attendances": attendances},
    )