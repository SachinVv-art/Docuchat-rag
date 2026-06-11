"""
DocuChat AI — Accounts App: Serializers
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """User registration serializer."""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('email', 'full_name', 'password', 'password_confirm')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = User.objects.create_user(
            username=validated_data['email'],  # use email as username
            email=validated_data['email'],
            full_name=validated_data.get('full_name', ''),
            password=validated_data['password'],
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """User profile serializer."""
    storage_used_mb = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'plan', 'monthly_messages',
                  'storage_used_bytes', 'storage_used_mb', 'created_at')
        read_only_fields = ('id', 'email', 'plan', 'monthly_messages',
                           'storage_used_bytes', 'created_at')
