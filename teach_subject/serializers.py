from rest_framework import serializers

from teach_subject.models import Subjects, TeacherSubjects


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subjects
        fields = ('id', 'name')
        read_only_fields = ('id',)


class TeacherSubjectSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source='subject.name', read_only=True)

    class Meta:
        model = TeacherSubjects
        fields = ('id', 'subject', 'subject_name', 'teacher')
        read_only_fields = ('id', 'teacher')
