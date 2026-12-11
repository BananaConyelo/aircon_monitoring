from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    path('building/<slug:code>/', views.building_detail_view, name='building_detail'),
    path('building/<slug:building_code>/add-classroom/', views.classroom_create_view, name='classroom_create_in_building'),
    path('classroom/add/', views.classroom_create_view, name='classroom_create'),
    path('classroom/<int:classroom_id>/edit/', views.classroom_edit_view, name='classroom_edit'),
    path('classroom/<int:classroom_id>/delete/', views.classroom_delete_view, name='classroom_delete'),
    
    path('log/', views.log_create_view, name='log_create'),
    path('log/<int:classroom_id>/', views.log_create_view, name='log_classroom'),
    path('quick-toggle/<int:classroom_id>/', views.quick_toggle_ac_view, name='quick_toggle'),
    
    path('records/', views.records_view, name='records'),
    path('summary/', views.summary_view, name='summary'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-dashboard/report/', views.admin_executive_report_view, name='admin_report'),
]
