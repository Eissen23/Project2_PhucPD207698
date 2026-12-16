from rest_framework import serializers

from meetings.models import Meetings, Reports


class MeetingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meetings
        fields = ('id', 'schedule_date', 'student_group', 'note')
        read_only_fields = ('id',)


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reports
        fields = ('id', 'cloud_url', 'report', 'meeting')
        read_only_fields = ('id',)
