from flask import Blueprint

api_bp = Blueprint("api", __name__)

from dermapp.api import routes  # noqa
