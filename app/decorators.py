from functools import wraps

from flask import abort
from flask_login import current_user


def admin_required(view):
    from flask_login import login_required

    @login_required
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapper
