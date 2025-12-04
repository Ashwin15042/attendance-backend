from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import verify_token
from .views import UserViewSet

router = DefaultRouter()
router.register(r'user', UserViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
    path('verifytoken/', verify_token, name="verifytoken"),
    path('api/leave/', include('leave.urls')),
    path('api/attendance/', include('attendance.urls')),
]
