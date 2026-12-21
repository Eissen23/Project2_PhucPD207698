from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response


class ApiResponse:
    """
    Standard API response wrapper.
    """

    @staticmethod
    def success(
            data=None,
            message="Success",
            status_code=status.HTTP_200_OK,
            meta=None
    ):
        payload = {
            "success": True,
            "message": message,
            "data": data
        }

        if meta is not None:
            payload["meta"] = meta

        return Response(payload, status=status_code)

    @staticmethod
    def error(
            message="Error",
            status_code=status.HTTP_400_BAD_REQUEST,
            errors=None
    ):
        payload = {
            "success": False,
            "message": message,
        }

        if errors is not None:
            payload["errors"] = errors

        return Response(payload, status=status_code)


class PaginatedResponse:
    """
    Helper to paginate a queryset or sequence and return a standard ApiResponse
    with pagination metadata.
    """

    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    @staticmethod
    def _parse_positive_int(raw_value, default_value, field_name):
        if raw_value is None or raw_value == "":
            return default_value, None
        try:
            value = int(raw_value)
        except (TypeError, ValueError):
            return None, f"Invalid {field_name}: must be a positive integer."
        if value < 1:
            return None, f"Invalid {field_name}: must be at least 1."
        return value, None

    @staticmethod
    def build_meta(page_obj, paginator):
        return {
            "current_page": page_obj.number,
            "total_count": paginator.count,
            "page_size": paginator.per_page,
            "total_page": paginator.num_pages,
            "has_previous_page": page_obj.has_previous(),
            "has_next_page": page_obj.has_next(),
        }

    @classmethod
    def paginate(
        cls,
        queryset,
        request,
        serializer_class,
        message="Success",
        status_code=status.HTTP_200_OK,
        page_size=None,
        serializer_context=None,
    ):
        default_page_size = page_size or getattr(settings, "REST_FRAMEWORK", {}).get(
            "PAGE_SIZE", cls.DEFAULT_PAGE_SIZE
        )

        page_number, page_err = cls._parse_positive_int(
            request.query_params.get("page"), 1, "page"
        )
        if page_err:
            return ApiResponse.error(page_err, status_code=status.HTTP_400_BAD_REQUEST)

        resolved_page_size, size_err = cls._parse_positive_int(
            request.query_params.get("page_size"), default_page_size, "page_size"
        )
        if size_err:
            return ApiResponse.error(size_err, status_code=status.HTTP_400_BAD_REQUEST)

        resolved_page_size = min(resolved_page_size, cls.MAX_PAGE_SIZE)

        if hasattr(queryset, "ordered") and not queryset.ordered:
            queryset = queryset.order_by("pk")

        paginator = Paginator(queryset, resolved_page_size)
        try:
            page_obj = paginator.page(page_number)
        except (EmptyPage, PageNotAnInteger):
            meta = {
                "current_page": page_number,
                "total_count": paginator.count,
                "page_size": paginator.per_page,
                "total_page": paginator.num_pages,
                "has_previous_page": page_number > 1 and paginator.count > 0,
                "has_next_page": False,
            }
            return ApiResponse.success(
                data=[],
                message=message,
                status_code=status_code,
                meta=meta,
            )

        serializer = serializer_class(
            page_obj.object_list,
            many=True,
            context=serializer_context or {},
        )
        return ApiResponse.success(
            data=serializer.data,
            message=message,
            status_code=status_code,
            meta=cls.build_meta(page_obj, paginator),
        )