from django.contrib import admin

from .models import BlogPost, ScholarshipUpdate


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
	list_display = ('title', 'is_published', 'author', 'created_at')
	list_filter = ('is_published', 'created_at')
	search_fields = ('title', 'content')
	prepopulated_fields = {'slug': ('title',)}


@admin.register(ScholarshipUpdate)
class ScholarshipUpdateAdmin(admin.ModelAdmin):
	list_display = ('title', 'is_published', 'deadline', 'author', 'created_at')
	list_filter = ('is_published', 'created_at', 'deadline')
	search_fields = ('title', 'summary')
	prepopulated_fields = {'slug': ('title',)}
