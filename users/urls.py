from django.urls import path
from .views import UserListCreateView, UserDetailView, ChangePasswordView, MeView

urlpatterns = [
    path('users/me/', MeView.as_view(), name='user-me'),
    path('users/', UserListCreateView.as_view(), name='user-list-create'),
    path('users/<uuid:id>/', UserDetailView.as_view(), name='user-detail'),
    path('users/<uuid:id>/change-password/', ChangePasswordView.as_view(), name='user-change-password'),
]
