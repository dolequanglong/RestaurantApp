from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
import cloudinary

app = Flask(__name__)

app.secret_key = "dino_youngkillerb"

app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:5225@localhost/restaurantapp?charset=utf8mb4"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True
app.config["PAGE_SIZE"] = 9

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login_process'

cloudinary.config(
    cloud_name="dmia4sdki",
    api_key="595166767185712",
    api_secret="nBO01bBlqslGGoI_nJuswVIxj-I"
)