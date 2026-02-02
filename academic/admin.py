from django.contrib import admin
from .models import AcademicClass, Course, Session


@admin.register(AcademicClass)
class AcademicClassAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "teacher", "academic_class")
    list_filter = ("teacher", "academic_class")
    search_fields = ("name", "code")
    filter_horizontal = ("students",)


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("course", "date", "start_time", "end_time", "is_active")
    list_filter = ("course", "is_active", "date")
