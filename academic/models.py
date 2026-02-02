from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone
import uuid


class AcademicClass(models.Model):
    """A class/group (e.g., 1A, L1 Info, G2, etc.)."""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.name


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True)

    # Optional academic grouping (Admin can use it to organize)
    academic_class = models.ForeignKey(
        AcademicClass, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses"
    )

    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        limit_choices_to={"role": "teacher"},
        related_name="courses",
    )

    # Students enrolled in this course (Admin-managed)
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="enrolled_courses",
        limit_choices_to={"role": "student"},
    )

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class Session(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    # Token for QR code - unique to this session
    token = models.CharField(max_length=64, default=uuid.uuid4, unique=True, editable=False)

    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.course.code} - {self.date}"

    def start_datetime(self):
        return timezone.make_aware(timezone.datetime.combine(self.date, self.start_time))
