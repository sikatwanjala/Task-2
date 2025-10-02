from rest_framework import viewsets
from django.shortcuts import get_object_or_404
from .models import Task, Tag
from .serializers import TaskSerializer, TagSerializer
from .permissions import IsOwner
from .filters import TaskFilter
from rest_framework import viewsets, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend




class IsOwner(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user

class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Tag.objects.none()
        return Tag.objects.filter(owner=user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [IsOwner]
    filterset_class = TaskFilter
    filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    filterset_fields = ["status", "priority", "tags"]
    search_fields = ['title', 'description']
    ordering_fields = ['due_date', 'created_at']

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user).prefetch_related('tags')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def get_object(self):
        obj = get_object_or_404(Task, pk=self.kwargs['pk'], owner=self.request.user)
        self.check_object_permissions(self.request, obj)
        return obj
