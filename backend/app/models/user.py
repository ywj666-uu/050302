from datetime import datetime
from app import db
from werkzeug.security import generate_password_hash, check_password_hash

class Major(db.Model):
    __tablename__ = 'majors'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    students = db.relationship('User', backref='major_info', lazy='dynamic')
    courses = db.relationship('Course', backref='major_info', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'description': self.description
        }

class Grade(db.Model):
    __tablename__ = 'grades'
    
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.Integer, unique=True, nullable=False)
    name = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    students = db.relationship('User', backref='grade_info', lazy='dynamic')
    courses = db.relationship('Course', backref='grade_info', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'year': self.year,
            'name': self.name
        }

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    openid = db.Column(db.String(100), unique=True, nullable=False, index=True)
    unionid = db.Column(db.String(100), unique=True, index=True)
    
    nickname = db.Column(db.String(100))
    avatar_url = db.Column(db.String(500))
    phone = db.Column(db.String(20), index=True)
    email = db.Column(db.String(100))
    
    student_id = db.Column(db.String(50), unique=True, index=True)
    real_name = db.Column(db.String(50))
    major_id = db.Column(db.Integer, db.ForeignKey('majors.id'), index=True)
    grade_id = db.Column(db.Integer, db.ForeignKey('grades.id'), index=True)
    
    balance = db.Column(db.Float, default=0.0)
    credit_score = db.Column(db.Integer, default=100)
    
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login_at = db.Column(db.DateTime)
    
    books = db.relationship('Book', backref='owner', lazy='dynamic')
    buyer_transactions = db.relationship('Transaction', foreign_keys='Transaction.buyer_id', backref='buyer', lazy='dynamic')
    seller_transactions = db.relationship('Transaction', foreign_keys='Transaction.seller_id', backref='seller', lazy='dynamic')
    book_history = db.relationship('UserBookHistory', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        if hasattr(self, 'password_hash'):
            return check_password_hash(self.password_hash, password)
        return False
    
    def to_dict(self, include_sensitive=False):
        data = {
            'id': self.id,
            'nickname': self.nickname,
            'avatar_url': self.avatar_url,
            'phone': self.phone if include_sensitive else None,
            'student_id': self.student_id,
            'real_name': self.real_name,
            'major': self.major_info.to_dict() if self.major_info else None,
            'grade': self.grade_info.to_dict() if self.grade_info else None,
            'credit_score': self.credit_score,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_sensitive:
            data['email'] = self.email
            data['balance'] = self.balance
        return data
    
    def get_junior_students(self):
        if not self.grade_id or not self.major_id:
            return []
        
        current_grade = Grade.query.get(self.grade_id)
        if not current_grade:
            return []
        
        junior_grades = Grade.query.filter(Grade.year > current_grade.year).all()
        junior_grade_ids = [g.id for g in junior_grades]
        
        return User.query.filter(
            User.major_id == self.major_id,
            User.grade_id.in_(junior_grade_ids),
            User.id != self.id,
            User.is_active == True
        ).all()
