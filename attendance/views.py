from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import User
from academic.models import Session
from .models import AttendanceRecord
from .utils import verify_signed_payload


@login_required
def mark_attendance(request, token: str):
    """Backward-compatible endpoint: /attendance/mark/<token>/"""
    if not request.user.is_student():
        messages.error(request, "Only students can mark attendance.")
        return redirect("dashboard")

    session = get_object_or_404(Session, token=token)
    return _mark_for_session(request, session)


@login_required
def mark_attendance_signed(request):
    """New endpoint used by QR codes: /attendance/qr/?p=...&s=..."""
    if not request.user.is_student():
        messages.error(request, "Only students can mark attendance.")
        return redirect("dashboard")

    payload = request.GET.get("p") or ""
    sig = request.GET.get("s") or ""
    data = verify_signed_payload(payload, sig)
    if not data:
        return render(request, "attendance/error.html", {"message": "Invalid QR code (signature check failed)."})

    session_id = data.get("sid")
    token = data.get("tok")
    iat = data.get("iat")

    if not session_id or not token or not iat:
        return render(request, "attendance/error.html", {"message": "Invalid QR code (missing data)."})

    session = get_object_or_404(Session, pk=session_id, token=token)
    return _mark_for_session(request, session, issued_at=int(iat))


def _mark_for_session(request, session: Session, issued_at: int | None = None):
    # Validate enrollment (prevents students checking into other classes)
    if not session.course.students.filter(pk=request.user.pk).exists():
        return render(request, "attendance/error.html", {"message": "You are not enrolled in this course."})

    now = timezone.now()
    session_start = timezone.make_aware(timezone.datetime.combine(session.date, session.start_time))
    expiration_time = session_start + timezone.timedelta(minutes=30)

    if issued_at is not None:
        issued_dt = timezone.datetime.fromtimestamp(issued_at, tz=timezone.get_current_timezone())
        # Reject if QR was generated too far in the past (simple replay protection)
        if issued_dt < session_start - timezone.timedelta(minutes=5) or issued_dt > expiration_time:
            return render(request, "attendance/error.html", {"message": "This QR code is not active for this session."})

    if now > expiration_time or not session.is_active:
        return render(request, "attendance/error.html", {"message": "This QR code has expired."})

    record, created = AttendanceRecord.objects.get_or_create(
        student=request.user, session=session, defaults={"status": "present"}
    )
    if not created:
        messages.info(request, "You have already marked attendance for this session.")
        return redirect("dashboard")

    messages.success(request, f"Attendance marked for {session.course.name}")
    return render(request, "attendance/success.html", {"session": session})


@login_required
def student_history(request):
    if not request.user.is_student():
        return redirect("dashboard")

    records = AttendanceRecord.objects.filter(student=request.user).select_related("session", "session__course").order_by(
        "-timestamp"
    )
    return render(request, "attendance/student_history.html", {"records": records})


@login_required
def scan_qr(request):
    if not request.user.is_student():
        messages.error(request, "Only students can scan QR codes.")
        return redirect("dashboard")
    return render(request, "attendance/scan_qr.html")


@login_required
def mark_manual_attendance(request, session_id: int):
    if not request.user.is_teacher() and not request.user.is_superuser:
        messages.error(request, "Only teachers can mark attendance manually.")
        return redirect("dashboard")

    session = get_object_or_404(Session, pk=session_id)

    # Teachers can only mark for their own course
    if request.user.role == "teacher" and session.course.teacher != request.user:
        messages.error(request, "You are not allowed to edit this session.")
        return redirect("dashboard")

    if request.method == "POST":
        student_id = request.POST.get("student_id")
        student = get_object_or_404(User, pk=student_id, role="student")

        # Enrolled-only
        if not session.course.students.filter(pk=student.pk).exists():
            messages.error(request, f"{student.username} is not enrolled in this course.")
            return redirect("session_detail", pk=session_id)

        AttendanceRecord.objects.update_or_create(
            student=student, session=session, defaults={"status": "present"}
        )
        messages.success(request, f"Marked {student.username} as present.")

    return redirect("session_detail", pk=session_id)
