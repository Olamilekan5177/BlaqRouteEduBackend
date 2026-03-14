from django.urls import path

from .views import (
    AdminLoginView,
    AdminLogoutView,
    AdminSignupView,
    BlogPostCollectionAPIView,
    BlogPostDetailAPIView,
    DashboardView,
    ScholarshipCollectionAPIView,
    ScholarshipDetailAPIView,
)

app_name = 'portal'

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),

    # auth
    path('signup/', AdminSignupView.as_view(), name='signup'),
    path('login/', AdminLoginView.as_view(), name='login'),
    path('logout/', AdminLogoutView.as_view(), name='logout'),

    # REST-style endpoints
    path('blog-posts/', BlogPostCollectionAPIView.as_view(), name='blog-posts'),
    path('blog-posts/<int:pk>/', BlogPostDetailAPIView.as_view(), name='blog-post-detail'),
    path('scholarships/', ScholarshipCollectionAPIView.as_view(), name='scholarships'),
    path('scholarships/<int:pk>/', ScholarshipDetailAPIView.as_view(), name='scholarship-detail'),
]
