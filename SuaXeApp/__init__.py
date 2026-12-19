from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.secret_key = "sua-xe-secret-key-2026"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "mysql+pymysql://root:12345@localhost/SuaXedb?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True

db = SQLAlchemy(app)