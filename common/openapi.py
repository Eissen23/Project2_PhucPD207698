from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, inline_serializer
from rest_framework import serializers


class PaginationMetaSerializer(serializers.Serializer):
    current_page = serializers.IntegerField()
    total_count = serializers.IntegerField()
    page_size = serializers.IntegerField()
    total_page = serializers.IntegerField()
    has_previous_page = serializers.BooleanField()
    has_next_page = serializers.BooleanField()


class ApiErrorSerializer(serializers.Serializer):
    success = serializers.BooleanField(default=False)
    message = serializers.CharField()
    errors = serializers.JSONField(required=False)


PAGINATION_PARAMETERS = [
    OpenApiParameter(
        name='page',
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Page number (1-indexed).',
    ),
    OpenApiParameter(
        name='page_size',
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        required=False,
        description='Number of items per page (max 100).',
    ),
]


def api_success_schema(name, data_serializer=None, many=False, message='Success'):
    fields = {
        'success': serializers.BooleanField(default=True),
        'message': serializers.CharField(default=message),
    }
    if data_serializer is not None:
        if isinstance(data_serializer, serializers.BaseSerializer):
            fields['data'] = data_serializer
        else:
            fields['data'] = data_serializer(many=many)
    return inline_serializer(name=name, fields=fields)


def paginated_schema(name, item_serializer, message='Success'):
    return inline_serializer(
        name=name,
        fields={
            'success': serializers.BooleanField(default=True),
            'message': serializers.CharField(default=message),
            'data': item_serializer(many=True),
            'meta': PaginationMetaSerializer(),
        },
    )


def error_response(description):
    return OpenApiResponse(response=ApiErrorSerializer, description=description)
