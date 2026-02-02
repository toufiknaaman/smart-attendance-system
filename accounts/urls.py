from django.urls import path, include
from . import views

urlpatterns = [
    path('', include('django.contrib.auth.urls')),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),

    # Custom admin pages (in addition to Django admin)
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/create/', views.admin_create_user, name='admin_create_user'),

    path('profile/', views.profile, name='profile'),
]
