"""Flask extensions initialization."""
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail

# Initialize SQLAlchemy
db = SQLAlchemy()

# Initialize Flask-Mail
mail = Mail()

