from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from SuaXeApp import utils
from flask_login import LoginManager

app = Flask(__name__)

app.jinja_env.filters["vnd"] = utils.format_vnd

app.secret_key = "sua-xe-secret-key-2026"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "mysql+pymysql://root:Admin0321@localhost/quanlytrungtamsuaxe?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True

db = SQLAlchemy(app)
login = LoginManager(app)