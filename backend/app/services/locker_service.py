from datetime import datetime, timedelta
from app import db
from app.models import Locker, LockerUsage, LockerStatus, LockerUsageStatus, LockerLocation

class LockerService:
    def find_available_locker(self, location_id=None, size='medium'):
        query = Locker.query.filter_by(
            status=LockerStatus.AVAILABLE,
            size=size
        )
        
        if location_id:
            query = query.filter_by(location_id=location_id)
        
        return query.first()
    
    def create_locker_usage(self, locker_id, user_id, transaction_id=None, usage_hours=48):
        locker = Locker.query.get(locker_id)
        if not locker or locker.status != LockerStatus.AVAILABLE:
            return None, {'error': '快递柜不可用'}
        
        usage = LockerUsage()
        usage.usage_no = usage.generate_usage_no()
        usage.locker_id = locker_id
        usage.user_id = user_id
        usage.status = LockerUsageStatus.PENDING
        usage.deposit_code = usage.generate_code(6)
        usage.pickup_code = usage.generate_code(6)
        usage.expire_time = datetime.utcnow() + timedelta(hours=usage_hours)
        
        db.session.add(usage)
        
        locker.status = LockerStatus.OCCUPIED
        
        db.session.commit()
        
        return usage, None
    
    def confirm_deposit(self, usage_id, deposit_code):
        usage = LockerUsage.query.get(usage_id)
        if not usage:
            return None, {'error': '使用记录不存在'}
        
        if usage.status != LockerUsageStatus.PENDING:
            return None, {'error': '状态错误，无法确认寄存'}
        
        if usage.deposit_code != deposit_code:
            return None, {'error': '取件码错误'}
        
        if usage.expire_time and datetime.utcnow() > usage.expire_time:
            usage.status = LockerUsageStatus.EXPIRED
            db.session.commit()
            return None, {'error': '寄存码已过期'}
        
        usage.status = LockerUsageStatus.IN_USE
        usage.deposit_time = datetime.utcnow()
        
        db.session.commit()
        
        return usage, None
    
    def confirm_pickup(self, usage_id, pickup_code):
        usage = LockerUsage.query.get(usage_id)
        if not usage:
            return None, {'error': '使用记录不存在'}
        
        if usage.status != LockerUsageStatus.IN_USE:
            return None, {'error': '状态错误，无法确认取件'}
        
        if usage.pickup_code != pickup_code:
            return None, {'error': '取件码错误'}
        
        usage.status = LockerUsageStatus.COMPLETED
        usage.pickup_time = datetime.utcnow()
        
        if usage.locker:
            usage.locker.status = LockerStatus.AVAILABLE
        
        db.session.commit()
        
        return usage, None
    
    def cancel_locker_usage(self, usage_id):
        usage = LockerUsage.query.get(usage_id)
        if not usage:
            return None, {'error': '使用记录不存在'}
        
        if usage.status not in [LockerUsageStatus.PENDING, LockerUsageStatus.IN_USE]:
            return None, {'error': '无法取消当前状态的使用'}
        
        usage.status = LockerUsageStatus.COMPLETED
        
        if usage.locker:
            usage.locker.status = LockerStatus.AVAILABLE
        
        db.session.commit()
        
        return usage, None
    
    def get_locker_locations(self, include_lockers=False):
        locations = LockerLocation.query.filter_by(is_active=True).all()
        
        result = []
        for loc in locations:
            loc_dict = loc.to_dict()
            
            if include_lockers:
                lockers = Locker.query.filter_by(location_id=loc.id).all()
                loc_dict['lockers'] = [l.to_dict() for l in lockers]
                loc_dict['available_count'] = sum(
                    1 for l in lockers if l.status == LockerStatus.AVAILABLE
                )
                loc_dict['total_count'] = len(lockers)
            
            result.append(loc_dict)
        
        return result
    
    def get_locker_status(self, locker_id):
        locker = Locker.query.get(locker_id)
        if not locker:
            return None
        
        result = locker.to_dict(include_location=True)
        
        current_usage = LockerUsage.query.filter_by(
            locker_id=locker_id,
            status=LockerUsageStatus.IN_USE
        ).first()
        
        if current_usage:
            result['current_usage'] = current_usage.to_dict()
        
        return result
    
    def get_user_lockers(self, user_id, status=None):
        query = LockerUsage.query.filter_by(user_id=user_id)
        
        if status:
            if isinstance(status, str):
                status_enum = LockerUsageStatus(status)
            else:
                status_enum = status
            query = query.filter_by(status=status_enum)
        
        usages = query.order_by(LockerUsage.created_at.desc()).all()
        
        return [u.to_dict(include_locker=True) for u in usages]
    
    def initialize_demo_lockers(self):
        locations = [
            {
                'name': '图书馆快递柜',
                'building': '图书馆',
                'floor': '1楼大厅',
                'description': '靠近图书馆正门',
                'latitude': 39.9042,
                'longitude': 116.4074
            },
            {
                'name': '教学楼A快递柜',
                'building': '教学楼A',
                'floor': '1楼',
                'description': '靠近教学楼入口',
                'latitude': 39.9045,
                'longitude': 116.4078
            },
            {
                'name': '宿舍楼1号楼快递柜',
                'building': '宿舍楼1号楼',
                'floor': '1楼大厅',
                'description': '男生宿舍楼',
                'latitude': 39.9038,
                'longitude': 116.4070
            }
        ]
        
        created_count = 0
        
        for loc_data in locations:
            location = LockerLocation.query.filter_by(name=loc_data['name']).first()
            if not location:
                location = LockerLocation(**loc_data)
                db.session.add(location)
                db.session.flush()
                
                for i in range(1, 11):
                    locker = Locker()
                    locker.locker_no = f"{location.name[:2]}{i:03d}"
                    locker.location_id = location.id
                    locker.size = 'medium' if i <= 8 else 'large'
                    locker.status = LockerStatus.AVAILABLE
                    db.session.add(locker)
                    created_count += 1
        
        db.session.commit()
        return created_count
