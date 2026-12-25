from flask import Flask, send_file, jsonify, request
from pathlib import Path
from .config import Settings
from .routes import register_routes

def create_app(test_config=None):
    app=Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=2*1024*1024)
    if test_config: app.config.update(test_config)
    app.extensions['studio_settings']=Settings.from_env()
    register_routes(app)
    return app
