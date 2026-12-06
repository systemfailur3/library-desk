from flask import Blueprint, redirect, request, url_for

from app.i18n import set_lang

lang_bp = Blueprint("lang", __name__)

@lang_bp.route("/lang/<code>")
def switch(code: str):

    set_lang(code)
    target = request.referrer or url_for("main.index")
    return redirect(target)
