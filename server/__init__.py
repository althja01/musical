# server/__init__.py
import pathlib
from flask import Flask
from flask_cors import CORS
from .crud_sqlalchemy import init_db, get_session
from .routes import view, edit, register_home_route
from .logic import load_students_from_csv

def create_app():
    templates_path = pathlib.Path(__file__).parent.parent / "templates"
    static_path = pathlib.Path(__file__).parent.parent / "static"
    app = Flask(__name__, template_folder=str(templates_path), static_folder=str(static_path))
    CORS(app)

    # register blueprints
    app.register_blueprint(view)
    app.register_blueprint(edit)

    register_home_route(app)

    # init DB on startup if necessary
    init_db()
    load_students_from_csv(get_session(), pathlib.Path(__file__).parent.parent / "data" / "cast.csv")
    return app

application = create_app()
