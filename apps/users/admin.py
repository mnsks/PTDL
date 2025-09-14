from django.contrib import admin

from .models import Team, SkillTag, UserProfile

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'lead', 'parent', 'is_active', 'weekly_capacity_hours')
    search_fields = ('name',)
    list_filter = ('is_active',)
    raw_id_fields = ('lead', 'parent')

@admin.register(SkillTag)
class SkillTagAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    search_fields = ('name', 'category')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'team', 'manager', 'is_active')
    search_fields = ('user__username', 'user__email', 'role')
    list_filter = ('role', 'is_active', 'team')
    raw_id_fields = ('user', 'team', 'manager')
    filter_horizontal = ('skills',)
