from django.contrib import admin

from authentication.models import StudentClasses, Students, Teachers, UserAccount

admin.site.register(UserAccount)
admin.site.register(Students)
admin.site.register(Teachers)
admin.site.register(StudentClasses)
