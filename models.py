from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()
now = lambda: datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True)
    password = db.Column(db.String(256), nullable=False)
    quota = db.Column(db.Integer, nullable=False)
    email_verified = db.Column(db.Boolean, nullable=False, default=False)

class Folder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    parent_id = db.Column(db.ForeignKey("folder.id"), index=True)
    name = db.Column(db.String(200), nullable=False)

class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    folder_id = db.Column(db.ForeignKey("folder.id"), index=True)
    name = db.Column(db.String(200), nullable=False)
    stored = db.Column(db.String(32), unique=True, nullable=False)
    size = db.Column(db.Integer, nullable=False)
    sha256 = db.Column(db.String(64), index=True)
    created = db.Column(db.DateTime, default=now)
    deleted = db.Column(db.DateTime)
    favorite = db.Column(db.Boolean, nullable=False, default=False)
