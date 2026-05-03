from datetime import datetime
from enum import Enum
from app import db

class TransactionType(Enum):
    SALE = '出售'
    RENTAL = '借阅'

class TransactionStatus(Enum):
    PENDING = '待确认'
    CONFIRMED = '已确认'
    PICKUP_READY = '待取件'
    IN_TRANSIT = '运输中'
    COMPLETED = '已完成'
    CANCELLED = '已取消'
    DISPUTED = '纠纷中'

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    
    transaction_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    type = db.Column(db.Enum(TransactionType), nullable=False)
    
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False, index=True)
    
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    price = db.Column(db.Float, nullable=False)
    deposit = db.Column(db.Float, default=0.0)
    
    rental_days = db.Column(db.Integer)
    rental_start_date = db.Column(db.DateTime)
    rental_end_date = db.Column(db.DateTime)
    
    status = db.Column(db.Enum(TransactionStatus), default=TransactionStatus.PENDING, index=True)
    
    locker_usage_id = db.Column(db.Integer, db.ForeignKey('locker_usages.id'))
    
    seller_confirm_at = db.Column(db.DateTime)
    buyer_confirm_at = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    notes = db.Column(db.Text)
    
    locker_usage = db.relationship('LockerUsage', backref='transaction', uselist=False)
    
    def generate_transaction_no(self):
        from datetime import datetime
        import random
        import string
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f'TXN{timestamp}{random_chars}'
    
    def to_dict(self, include_details=True):
        data = {
            'id': self.id,
            'transaction_no': self.transaction_no,
            'type': self.type.value if self.type else None,
            'book_id': self.book_id,
            'seller_id': self.seller_id,
            'buyer_id': self.buyer_id,
            'price': self.price,
            'deposit': self.deposit,
            'rental_days': self.rental_days,
            'rental_start_date': self.rental_start_date.isoformat() if self.rental_start_date else None,
            'rental_end_date': self.rental_end_date.isoformat() if self.rental_end_date else None,
            'status': self.status.value if self.status else None,
            'locker_usage_id': self.locker_usage_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'notes': self.notes
        }
        
        if include_details:
            if self.book:
                data['book'] = self.book.to_dict()
            if self.seller:
                data['seller'] = self.seller.to_dict()
            if self.buyer:
                data['buyer'] = self.buyer.to_dict()
            if self.locker_usage:
                data['locker_usage'] = self.locker_usage.to_dict()
        
        return data
