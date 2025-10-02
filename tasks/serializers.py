from rest_framework import serializers
from datetime import date
from .models import Task, Tag

class TagSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tag
        fields = ['id', 'name']

    def validate_name(self, value):
        user = self.context['request'].user
        if Tag.objects.filter(owner=user, name__iexact=value).exists():
            raise serializers.ValidationError('Tag with this name already exists for this user.')
        return value

class TaskSerializer(serializers.ModelSerializer):
    tags = serializers.PrimaryKeyRelatedField(queryset=Tag.objects.all(), many=True, required=False)
    owner = serializers.ReadOnlyField(source='owner.username')

    class Meta:
        model = Task
        fields = ['id', 'owner', 'title', 'description', 'status', 'priority', 'due_date', 'tags', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at', 'owner']

    def validate_title(self, value):
        if not (1 <= len(value) <= 200):
            raise serializers.ValidationError('Title must be between 1 and 200 characters.')
        return value

    def validate_status(self, value):
        allowed = {c[0] for c in Task.STATUS_CHOICES}
        if value not in allowed:
            raise serializers.ValidationError(f"Status must be one of {', '.join(allowed)}")
        return value

    def validate_priority(self, value):
        allowed = {c[0] for c in Task.PRIORITY_CHOICES}
        if value not in allowed:
            raise serializers.ValidationError(f"Priority must be one of {', '.join(allowed)}")
        return value

    def validate_due_date(self, value):
        if value and value < date.today():
            raise serializers.ValidationError('Due date must be today or in the future.')
        return value

    def create(self, validated_data):
        tags = validated_data.pop('tags', [])
        task = Task.objects.create(owner=self.context['request'].user, **validated_data)
        if tags:
            task.tags.set(tags)
        return task

    def update(self, instance, validated_data):
        tags = validated_data.pop('tags', None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if tags is not None:
            instance.tags.set(tags)
        return instance
