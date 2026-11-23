from django import template

from apps.community.permissions import can_delete as _can_delete
from apps.community.permissions import is_moderator as _is_moderator

register = template.Library()


@register.filter
def is_moderator(user):
    return _is_moderator(user)


@register.simple_tag
def can_delete(user, obj):
    return _can_delete(user, obj)
