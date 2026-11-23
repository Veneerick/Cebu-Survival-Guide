from django.contrib import admin

from .models import Comment, CommunityNote, Like, ModerationLog, NoteRating, Post, Report

admin.site.register(Post)
admin.site.register(Like)
admin.site.register(Comment)
admin.site.register(CommunityNote)
admin.site.register(NoteRating)
admin.site.register(Report)
admin.site.register(ModerationLog)
