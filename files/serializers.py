from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from files.models import MediaFile
from files.validators import validate_file_mime_type, validate_file_size


class MediaFileSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = MediaFile
        fields = [  # noqa: RUF012
            'id',
            'original_name',
            'mime_type',
            'size',
            'usage',
            'owner',
            'student_group',
            'meeting',
            'report',
            'project_task',
            'download_url',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_download_url(self, obj) -> str:
        request = self.context.get('request')
        path = f'/files/{obj.id}/download/'
        return request.build_absolute_uri(path) if request else path


class MediaFileUploadSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)

    class Meta:
        model = MediaFile
        fields = [  # noqa: RUF012
            'file',
            'usage',
            'student_group',
            'meeting',
            'report',
            'project_task',
        ]

    def validate_file(self, uploaded_file):
        try:
            validate_file_size(uploaded_file)
            detected_mime = validate_file_mime_type(uploaded_file)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)

        self._validated_mime_type = detected_mime
        return uploaded_file

    def validate(self, attrs):
        student_group = attrs.get('student_group')
        meeting = attrs.get('meeting')
        report = attrs.get('report')
        project_task = attrs.get('project_task')

        if report is not None:
            if meeting is None and report.meeting_id:
                meeting = report.meeting
                attrs['meeting'] = meeting
            elif meeting is not None and report.meeting_id and report.meeting_id != meeting.id:
                raise serializers.ValidationError({'report': 'Report does not belong to the specified meeting.'})

        if meeting is not None and meeting.student_group_id:
            if student_group is None:
                student_group = meeting.student_group
                attrs['student_group'] = student_group
            elif student_group.id != meeting.student_group_id:
                raise serializers.ValidationError({'meeting': 'Meeting does not belong to the specified student group.'})

        if project_task is not None:
            if student_group is None:
                student_group = project_task.student_group
                attrs['student_group'] = student_group
            elif student_group.id != project_task.student_group_id:
                raise serializers.ValidationError(
                    {'project_task': 'Project task does not belong to the specified student group.'}
                )

        return attrs

    def create(self, validated_data):
        uploaded_file = validated_data.pop('file')
        owner = self.context['request'].user
        mime_type = getattr(self, '_validated_mime_type', 'application/octet-stream')

        instance = MediaFile(
            owner=owner,
            original_name=uploaded_file.name[:255],
            mime_type=mime_type,
            size=uploaded_file.size,
            **validated_data,
        )
        instance.file = uploaded_file
        instance.save()
        return instance
