import django_filters
from .models import Task

class TaskFilter(django_filters.FilterSet):
    tag = django_filters.NumberFilter(field_name='tags__id')
    due_before = django_filters.DateFilter(field_name='due_date', lookup_expr='lte')
    due_after = django_filters.DateFilter(field_name='due_date', lookup_expr='gte')

    class Meta:
        model = Task
        fields = ['status', 'priority', 'tag', 'due_before', 'due_after']
