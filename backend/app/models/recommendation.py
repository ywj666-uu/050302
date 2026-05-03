from datetime import datetime
from enum import Enum
from app import db

class InteractionType(Enum):
    VIEW = '浏览'
    FAVORITE = '收藏'
    RENT = '借阅'
    BUY = '购买'
    SEARCH = '搜索'

class UserBookHistory(db.Model):
    __tablename__ = 'user_book_history'
    
    id = db.Column(db.Integer, primary_key=True)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    
    interaction_type = db.Column(db.Enum(InteractionType), nullable=False, index=True)
    
    rating = db.Column(db.Float)
    review = db.Column(db.Text)
    
    duration = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        db.Index('idx_user_book_interaction', 'user_id', 'book_id', 'interaction_type'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'book_id': self.book_id,
            'interaction_type': self.interaction_type.value if self.interaction_type else None,
            'rating': self.rating,
            'review': self.review,
            'duration': self.duration,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class BookSimilarity(db.Model):
    __tablename__ = 'book_similarities'
    
    id = db.Column(db.Integer, primary_key=True)
    
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    similar_book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    
    similarity_score = db.Column(db.Float, nullable=False)
    
    similarity_type = db.Column(db.String(50))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('book_id', 'similar_book_id', name='_book_similarity_uc'),
        db.Index('idx_book_similarity_score', 'book_id', 'similarity_score'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'book_id': self.book_id,
            'similar_book_id': self.similar_book_id,
            'similarity_score': self.similarity_score,
            'similarity_type': self.similarity_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
