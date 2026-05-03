from datetime import datetime
from app import db

class Course(db.Model):
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    
    name = db.Column(db.String(200), nullable=False, index=True)
    code = db.Column(db.String(50), index=True)
    
    major_id = db.Column(db.Integer, db.ForeignKey('majors.id'), index=True)
    grade_id = db.Column(db.Integer, db.ForeignKey('grades.id'), index=True)
    
    semester = db.Column(db.String(50))
    credit = db.Column(db.Float)
    
    description = db.Column(db.Text)
    
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    course_books = db.relationship('CourseBook', backref='course', lazy='dynamic')
    
    def to_dict(self, include_books=False):
        data = {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'major': self.major_info.to_dict() if self.major_info else None,
            'grade': self.grade_info.to_dict() if self.grade_info else None,
            'semester': self.semester,
            'credit': self.credit,
            'description': self.description,
            'is_active': self.is_active
        }
        
        if include_books:
            data['books'] = [cb.to_dict() for cb in self.course_books]
        
        return data

class CourseBook(db.Model):
    __tablename__ = 'course_books'
    
    id = db.Column(db.Integer, primary_key=True)
    
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False, index=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    
    is_required = db.Column(db.Boolean, default=True)
    priority = db.Column(db.Integer, default=1)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('course_id', 'book_id', name='_course_book_uc'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'course_id': self.course_id,
            'book': self.book.to_dict() if self.book else None,
            'is_required': self.is_required,
            'priority': self.priority
        }
