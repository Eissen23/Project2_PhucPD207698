from authentication.permissions import is_admin, is_teacher
from files.enums import FileUsage
from group.views import _user_can_access_group


def user_can_view_file(user, media_file):
    """
    Role & scope-based view permission for a MediaFile:
    - Staff/superuser: any file
    - Owner: their own files
    - Avatar usage: any authenticated user
    - Group/Meeting/Report/Task linked files: members of that group and its supervising teacher
    - General/unscoped files: private to owner and staff
    """
    if not user or not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if media_file.owner_id == user.id:
        return True
    if media_file.usage == FileUsage.AVATAR:
        return True

    group = media_file.get_effective_group()
    if group is not None:
        return _user_can_access_group(user, group)
    return False


def user_can_delete_file(user, media_file):
    """
    Only the file owner, supervising teacher of the associated group, or staff can delete.
    """
    if not user or not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if media_file.owner_id == user.id:
        return True
    if is_teacher(user):
        group = media_file.get_effective_group()
        if group is not None:
            return _user_can_access_group(user, group)
    return False
