from datetime import datetime
from enum import Enum
from app import db

class LockerStatus(Enum):
    AVAILABLE = '可用'
    OCCUPIED = '已占用'
    MAINTENANCE = '维护中'
    DISABLED = '已禁用'

class LockerUsageStatus(Enum):
    PENDING = '待使用'
    IN_USE = '使用中'
    COMPLETED = '已完成'
    EXPIRED = '已过期'

class LockerLocation(db.Model):
    __tablename__ = 'locker_locations'
    
    id = db.Column(db.Integer, primary_key=True)
    
    name = db.Column(db.String(200), nullable=False)
    building = db.Column(db.String(200))
    floor = db.Column(db.String(50))
    description = db.Column(db.Text)
    
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    lockers = db.relationship('Locker', backref='location', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'building': self.building,
            'floor': self.floor,
            'description': self.description,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'is_active': self.is_active
        }

class Locker(db.Model):
    __tablename__ = 'lockers'
    
    id = db.Column(db.Integer, primary_key=True)
    
    locker_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    location_id = db.Column(db.Integer, db.ForeignKey('locker_locations.id'), index=True)
    
    size = db.Column(db.String(20), default='medium')
    
    status = db.Column(db.Enum(LockerStatus), default=LockerStatus.AVAILABLE, index=True)
    
    qr_code = db.Column(db.String(500))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    usages = db.relationship('LockerUsage', backref='locker', lazy='dynamic')
    
    def to_dict(self, include_location=False):
        data = {
            'id': self.id,
            'locker_no': self.locker_no,
            'location_id': self.location_id,
            'size': self.size,
            'status': self.status.value if self.status else None,
            'qr_code': self.qr_code
        }
        
        if include_location and self.location:
            data['location'] = self.location.to_dict()
        
        return data

class LockerUsage(db.Model):
    __tablename__ = 'locker_usages'
    
    id = db.Column(db.Integer, primary_key=True)
    
    usage_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False, index=True)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    
    status = db.Column(db.Enum(LockerUsageStatus), default=LockerUsageStatus.PENDING, index=True)
    
    deposit_code = db.Column(db.String(20))
    pickup_code = db.Column(db.String(20))
    
    deposit_time = db.Column(db.DateTime)
    pickup_time = db.Column(db.DateTime)
    expire_time = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def generate_usage_no(self):
        from datetime import datetime
        import random
        import string
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_chars = ''.join(random.choices(string.digits, k=6))
        return f'LK{timestamp}{random_chars}'
    
    def generate_code(self, length=6):
        import random
        import string
        return ''.join(random.choices(string.digits, k=length))
    
    def to_dict(self, include_locker=False):
        data = {
            'id': self.id,
            'usage_no': self.usage_no,
            'locker_id': self.locker_id,
            'user_id': self.user_id,
            'status': self.status.value if self.status else None,
            'deposit_code': self.deposit_code,
            'pickup_code': self.pickup_code,
            'deposit_time': self.deposit_time.isoformat() if self.deposit_time else None,
            'pickup_time': self.pickup_time.isoformat() if self.pickup_time else None,
            'expire_time': self.expire_time.isoformat() if self.expire_time else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_locker and self.locker:
            data['locker'] = self.locker.to_dict(include_location=True)
        
        return data
