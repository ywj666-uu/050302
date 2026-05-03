from datetime import datetime
from enum import Enum
from app import db

class BookCondition(Enum):
    NEW = '全新'
    LIKE_NEW = '几乎全新'
    GOOD = '良好'
    FAIR = '一般'
    POOR = '较差'

class BookStatus(Enum):
    AVAILABLE = '可借阅'
    LENT = '已借出'
    RESERVED = '已预订'
    SOLD = '已出售'
    REMOVED = '已下架'

class Book(db.Model):
    __tablename__ = 'books'
    
    id = db.Column(db.Integer, primary_key=True)
    
    title = db.Column(db.String(200), nullable=False, index=True)
    subtitle = db.Column(db.String(200))
    author = db.Column(db.String(200))
    publisher = db.Column(db.String(200))
    publish_date = db.Column(db.String(50))
    edition = db.Column(db.String(100))
    isbn = db.Column(db.String(20), index=True)
    
    original_price = db.Column(db.Float)
    suggested_price = db.Column(db.Float)
    rental_price = db.Column(db.Float)
    
    condition = db.Column(db.Enum(BookCondition), default=BookCondition.GOOD)
    condition_description = db.Column(db.Text)
    
    cover_image = db.Column(db.String(500))
    images = db.Column(db.JSON)
    
    category = db.Column(db.String(100), index=True)
    tags = db.Column(db.JSON)
    
    description = db.Column(db.Text)
    
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    status = db.Column(db.Enum(BookStatus), default=BookStatus.AVAILABLE, index=True)
    
    view_count = db.Column(db.Integer, default=0)
    favorite_count = db.Column(db.Integer, default=0)
    
    can_sell = db.Column(db.Boolean, default=True)
    can_rent = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    transactions = db.relationship('Transaction', backref='book', lazy='dynamic')
    course_books = db.relationship('CourseBook', backref='book', lazy='dynamic')
    book_history = db.relationship('UserBookHistory', backref='book', lazy='dynamic')
    similarities = db.relationship('BookSimilarity', foreign_keys='BookSimilarity.book_id', backref='book', lazy='dynamic')
    
    def get_condition_score(self):
        condition_scores = {
            BookCondition.NEW: 1.0,
            BookCondition.LIKE_NEW: 0.9,
            BookCondition.GOOD: 0.7,
            BookCondition.FAIR: 0.5,
            BookCondition.POOR: 0.3
        }
        return condition_scores.get(self.condition, 0.5)
    
    def calculate_suggested_price(self, depreciation_rate=0.8, min_rate=0.2):
        if not self.original_price:
            return None
        
        condition_score = self.get_condition_score()
        age_factor = 1.0
        
        if self.publish_date:
            try:
                from datetime import datetime
                publish_year = int(self.publish_date[:4])
                current_year = datetime.now().year
                years_old = current_year - publish_year
                age_factor = max(0.5, 1.0 - years_old * 0.05)
            except:
                pass
        
        base_price = self.original_price * condition_score * age_factor
        
        depreciation = 1.0
        for _ in range(3):
            if base_price * depreciation < self.original_price * min_rate:
                break
            depreciation *= depreciation_rate
        
        suggested_price = max(base_price * depreciation, self.original_price * min_rate)
        suggested_price = round(suggested_price, 2)
        
        self.suggested_price = suggested_price
        self.rental_price = round(suggested_price * 0.3, 2)
        
        return suggested_price
    
    def to_dict(self, include_owner=False):
        data = {
            'id': self.id,
            'title': self.title,
            'subtitle': self.subtitle,
            'author': self.author,
            'publisher': self.publisher,
            'publish_date': self.publish_date,
            'edition': self.edition,
            'isbn': self.isbn,
            'original_price': self.original_price,
            'suggested_price': self.suggested_price,
            'rental_price': self.rental_price,
            'condition': self.condition.value if self.condition else None,
            'condition_description': self.condition_description,
            'cover_image': self.cover_image,
            'images': self.images,
            'category': self.category,
            'tags': self.tags,
            'description': self.description,
            'status': self.status.value if self.status else None,
            'view_count': self.view_count,
            'favorite_count': self.favorite_count,
            'can_sell': self.can_sell,
            'can_rent': self.can_rent,
            'owner_id': self.owner_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_owner and self.owner:
            data['owner'] = self.owner.to_dict()
        
        return data
