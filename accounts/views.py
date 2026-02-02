from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count
from django.shortcuts import redirect, render
from django.contrib.auth import logout
from django.core.exceptions import PermissionDenied

from academic.models import Course, Session
from attendance.models import AttendanceRecord
from accounts.models import User
from .forms import AdminCreateUserForm, ProfileUpdateForm

def is_admin_user(u):
    # استخدام الدالة الموجودة في الموديل للتحقق
    return u.is_authenticated and getattr(u, "role", None) == "ADMIN"

# التوجيه بعد تسجيل الدخول
def login_redirect(request):
    user = request.user
    if user.role == "ADMIN":
        return redirect("/admin/")
    elif user.role == "TEACHER":
        return redirect("teacher_dashboard")
    elif user.role == "STUDENT":
        return redirect("student_dashboard")
    else:
        logout(request)
        raise PermissionDenied("Invalid role")

# لوحة التحكم الرئيسية
@login_required
def dashboard(request):
    user = request.user
    # تم تعديل القيم هنا لتصبح Uppercase لتطابق قاعدة البيانات
    if user.role == "STUDENT":
        return redirect("student_dashboard")
    if user.role == "TEACHER":
        return redirect("teacher_dashboard")
    if user.role == "ADMIN":
        return redirect("admin_dashboard")
    return render(request, "base.html")

@login_required
def student_dashboard(request):
    # التحقق باستخدام الحروف الكبيرة
    if request.user.role != "STUDENT":
        return redirect("dashboard")

    courses = Course.objects.filter(students=request.user).order_by("code")
    records = AttendanceRecord.objects.filter(student=request.user).select_related("session", "session__course")

    chart_labels = []
    chart_data = []

    for course in courses:
        total_sessions = Session.objects.filter(course=course).count()
        my_attendance = records.filter(session__course=course).count()
        percentage = (my_attendance / total_sessions) * 100 if total_sessions else 0
        chart_labels.append(course.name)
        chart_data.append(round(percentage, 1))

    context = {
        "chart_labels": chart_labels,
        "chart_data": chart_data,
        "recent_records": records.order_by("-timestamp")[:5],
        "enrolled_courses": courses,
    }
    return render(request, "dashboard_student.html", context)

@login_required
def teacher_dashboard(request):
    # التحقق باستخدام الحروف الكبيرة
    if request.user.role != "TEACHER":
        return redirect("dashboard")

    courses = Course.objects.filter(teacher=request.user).order_by("code")
    course_names = []
    total_checkins = []

    for course in courses:
        count = AttendanceRecord.objects.filter(session__course=course).count()
        course_names.append(course.code)
        total_checkins.append(count)

    context = {
        "courses": courses,
        "chart_labels": course_names,
        "chart_data": total_checkins,
        "total_checkins": sum(total_checkins),
    }
    return render(request, "dashboard_teacher.html", context)

@user_passes_test(is_admin_user)
def admin_dashboard(request):
    # الفلترة باستخدام الحروف الكبيرة لضمان جلب البيانات الصحيحة
    total_students = User.objects.filter(role="STUDENT").count()
    total_teachers = User.objects.filter(role="TEACHER").count()
    total_courses = Course.objects.count()
    total_sessions = Session.objects.count()

    attendance_counts = (
        AttendanceRecord.objects.values("status").annotate(c=Count("id")).order_by("status")
    )

    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "total_courses": total_courses,
        "total_sessions": total_sessions,
        "attendance_counts": attendance_counts,
    }
    return render(request, "accounts/admin_dashboard.html", context)

@user_passes_test(is_admin_user)
def admin_create_user(request):
    if request.method == "POST":
        form = AdminCreateUserForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"User '{user.username}' created.")
            return redirect("admin_create_user")
    else:
        form = AdminCreateUserForm()
    return render(request, "accounts/admin_create_user.html", {"form": form})

@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated!")
            return redirect("profile")
    else:
        form = ProfileUpdateForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})