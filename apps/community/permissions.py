from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

MODERATOR_GROUP = 'Moderators'


def is_moderator(user):
    """Moderators are superusers, staff, or members of the 'Moderators' group."""
    if not getattr(user, 'is_authenticated', False):
        return False
    return user.is_superuser or user.is_staff or user.groups.filter(name=MODERATOR_GROUP).exists()


def can_delete(user, obj):
    """The author or any moderator can delete a post, comment or note."""
    return bool(getattr(user, 'is_authenticated', False)) and (obj.author_id == user.id or is_moderator(user))


def moderator_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not is_moderator(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
