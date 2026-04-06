"""
Users Views

Endpoints:
  POST   /api/auth/login/              → LoginView
  GET    /api/users/                   → list users (admin)
  POST   /api/users/                   → create user (admin)
  GET    /api/users/{id}/              → get user (admin or self)
  PATCH  /api/users/{id}/              → update role/status (admin)
  DELETE /api/users/{id}/              → soft-delete / deactivate (admin)
  POST   /api/users/{id}/change-password/ → change password (self)
  GET    /api/users/me/                → own profile
"""

from django.contrib.auth import authenticate
from rest_framework import status, filters
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework_simplejwt.tokens import RefreshToken

from permissions.permissions import CanManageUsers, IsAnyAuthenticatedUser
from .models import User
from .serializers import (
    UserCreateSerializer, UserUpdateSerializer, UserReadSerializer,
    ChangePasswordSerializer, LoginSerializer
)


def _success(data=None, message='', status_code=200):
    return Response({'success': True, 'message': message, 'data': data}, status=status_code)


class LoginView(APIView):
    """
    POST /api/auth/login/
    Returns JWT access + refresh tokens.
    """
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username=serializer.validated_data['email'],
            password=serializer.validated_data['password'],
        )

        if user is None:
            return Response(
                {'success': False, 'error': {'code': 'INVALID_CREDENTIALS', 'message': 'Invalid email or password.'}},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return Response(
                {'success': False, 'error': {'code': 'ACCOUNT_INACTIVE', 'message': 'Your account has been deactivated.'}},
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = RefreshToken.for_user(user)
        return _success({
            'access':  str(refresh.access_token),
            'refresh': str(refresh),
            'user':    UserReadSerializer(user).data,
        }, 'Login successful.')


class MeView(APIView):
    """GET /api/users/me/  — own profile"""
    permission_classes = [IsAnyAuthenticatedUser]

    def get(self, request):
        return _success(UserReadSerializer(request.user).data)

    def patch(self, request):
        """Users can update their own basic info (not role)."""
        allowed_fields = {'first_name', 'last_name'}
        data = {k: v for k, v in request.data.items() if k in allowed_fields}
        serializer = UserUpdateSerializer(request.user, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return _success(UserReadSerializer(request.user).data, 'Profile updated.')


class UserListCreateView(ListCreateAPIView):
    """
    GET  /api/users/ → admin lists all users
    POST /api/users/ → admin creates a user
    """
    queryset = User.objects.all()
    permission_classes = [CanManageUsers]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['email', 'first_name', 'last_name']
    ordering_fields = ['created_at', 'role', 'email']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserReadSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        role     = self.request.query_params.get('role')
        is_active = self.request.query_params.get('is_active')
        if role:
            qs = qs.filter(role=role)
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == 'true')
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return _success(UserReadSerializer(user).data, 'User created.', status.HTTP_201_CREATED)

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            data = UserReadSerializer(page, many=True).data
            return self.get_paginated_response({'success': True, 'data': data})
        return _success(UserReadSerializer(qs, many=True).data)


class UserDetailView(RetrieveUpdateDestroyAPIView):
    """
    GET    /api/users/{id}/ → admin or self
    PATCH  /api/users/{id}/ → admin updates role/status
    DELETE /api/users/{id}/ → admin deactivates (soft delete)
    """
    queryset = User.objects.all()
    lookup_field = 'id'

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsAnyAuthenticatedUser()]
        return [CanManageUsers()]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserUpdateSerializer
        return UserReadSerializer

    def retrieve(self, request, *args, **kwargs):
        user = self.get_object()
        # Users can only view their own profile; admins can view anyone
        if not request.user.is_admin and request.user != user:
            return Response(
                {'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Access denied.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        return _success(UserReadSerializer(user).data)

    def partial_update(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return _success(UserReadSerializer(user).data, 'User updated.')

    def destroy(self, request, *args, **kwargs):
        """Soft delete: mark user inactive instead of deleting."""
        user = self.get_object()
        if user == request.user:
            return Response(
                {'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'You cannot deactivate yourself.'}},
                status=status.HTTP_403_FORBIDDEN
            )
        user.is_active = False
        user.save(update_fields=['is_active'])
        return _success(message='User deactivated.')


class ChangePasswordView(APIView):
    """POST /api/users/{id}/change-password/"""
    permission_classes = [IsAnyAuthenticatedUser]

    def post(self, request, id):
        # Only self or admin
        try:
            target_user = User.objects.get(id=id)
        except User.DoesNotExist:
            return Response({'success': False, 'error': {'code': 'NOT_FOUND', 'message': 'User not found.'}}, status=404)

        if target_user != request.user and not request.user.is_admin:
            return Response({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Access denied.'}}, status=403)

        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        target_user.set_password(serializer.validated_data['new_password'])
        target_user.save()
        return _success(message='Password changed successfully.')
