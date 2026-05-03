from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Locker, LockerUsage, LockerStatus, LockerUsageStatus, Transaction, TransactionStatus
from app.services.locker_service import LockerService

lockers_bp = Blueprint('lockers', __name__)

locker_service = LockerService()

@lockers_bp.route('/locations', methods=['GET'])
@jwt_required(optional=True)
def get_locations():
    include_lockers = request.args.get('include_lockers', 'false').lower() == 'true'
    
    locations = locker_service.get_locker_locations(include_lockers=include_lockers)
    
    return jsonify({
        'locations': locations,
        'total': len(locations)
    }), 200

@lockers_bp.route('/', methods=['GET'])
@jwt_required(optional=True)
def list_lockers():
    location_id = request.args.get('location_id', type=int)
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Locker.query
    
    if location_id:
        query = query.filter_by(location_id=location_id)
    
    if status:
        try:
            status_enum = LockerStatus[status.upper()]
            query = query.filter_by(status=status_enum)
        except KeyError:
            pass
    
    pagination = query.order_by(Locker.locker_no).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'lockers': [l.to_dict(include_location=True) for l in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@lockers_bp.route('/<int:locker_id>', methods=['GET'])
@jwt_required()
def get_locker(locker_id):
    status = locker_service.get_locker_status(locker_id)
    
    if not status:
        return jsonify({'error': '快递柜不存在'}), 404
    
    return jsonify({
        'locker': status
    }), 200

@lockers_bp.route('/available', methods=['GET'])
@jwt_required()
def find_available():
    location_id = request.args.get('location_id', type=int)
    size = request.args.get('size', 'medium')
    
    locker = locker_service.find_available_locker(location_id=location_id, size=size)
    
    if not locker:
        return jsonify({
            'message': '暂无可用快递柜',
            'locker': None
        }), 200
    
    return jsonify({
        'locker': locker.to_dict(include_location=True)
    }), 200

@lockers_bp.route('/usage', methods=['POST'])
@jwt_required()
def create_usage():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'locker_id' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    locker_id = data.get('locker_id')
    transaction_id = data.get('transaction_id')
    usage_hours = data.get('usage_hours', 48)
    
    if transaction_id:
        transaction = Transaction.query.get(transaction_id)
        if not transaction:
            return jsonify({'error': '交易不存在'}), 404
        
        if transaction.buyer_id != user_id and transaction.seller_id != user_id:
            return jsonify({'error': '没有权限操作此交易'}), 403
        
        if transaction.status not in [TransactionStatus.CONFIRMED, TransactionStatus.PICKUP_READY]:
            return jsonify({'error': '交易状态不支持使用快递柜'}), 400
    
    usage, error = locker_service.create_locker_usage(
        locker_id=locker_id,
        user_id=user_id,
        transaction_id=transaction_id,
        usage_hours=usage_hours
    )
    
    if error:
        return jsonify(error), 400
    
    if transaction_id:
        transaction = Transaction.query.get(transaction_id)
        if transaction:
            transaction.locker_usage_id = usage.id
            transaction.status = TransactionStatus.PICKUP_READY
            db.session.commit()
    
    return jsonify({
        'message': '快递柜使用创建成功',
        'usage': usage.to_dict(include_locker=True)
    }), 201

@lockers_bp.route('/usage/<int:usage_id>', methods=['GET'])
@jwt_required()
def get_usage(usage_id):
    user_id = get_jwt_identity()
    
    usage = LockerUsage.query.get(usage_id)
    
    if not usage:
        return jsonify({'error': '使用记录不存在'}), 404
    
    if usage.user_id != user_id:
        return jsonify({'error': '没有权限查看此记录'}), 403
    
    return jsonify({
        'usage': usage.to_dict(include_locker=True)
    }), 200

@lockers_bp.route('/usage/<int:usage_id>/deposit', methods=['POST'])
@jwt_required()
def confirm_deposit(usage_id):
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'deposit_code' not in data:
        return jsonify({'error': '缺少寄存码'}), 400
    
    usage = LockerUsage.query.get(usage_id)
    
    if not usage:
        return jsonify({'error': '使用记录不存在'}), 404
    
    if usage.user_id != user_id:
        return jsonify({'error': '没有权限操作此记录'}), 403
    
    usage, error = locker_service.confirm_deposit(
        usage_id=usage_id,
        deposit_code=data.get('deposit_code')
    )
    
    if error:
        return jsonify(error), 400
    
    return jsonify({
        'message': '寄存确认成功',
        'usage': usage.to_dict(include_locker=True)
    }), 200

@lockers_bp.route('/usage/<int:usage_id>/pickup', methods=['POST'])
@jwt_required()
def confirm_pickup(usage_id):
    data = request.get_json()
    
    if not data or 'pickup_code' not in data:
        return jsonify({'error': '缺少取件码'}), 400
    
    usage = LockerUsage.query.get(usage_id)
    
    if not usage:
        return jsonify({'error': '使用记录不存在'}), 404
    
    usage, error = locker_service.confirm_pickup(
        usage_id=usage_id,
        pickup_code=data.get('pickup_code')
    )
    
    if error:
        return jsonify(error), 400
    
    if usage.transaction:
        transaction = usage.transaction
        if transaction.status == TransactionStatus.PICKUP_READY:
            transaction.status = TransactionStatus.IN_TRANSIT
            db.session.commit()
    
    return jsonify({
        'message': '取件确认成功',
        'usage': usage.to_dict(include_locker=True)
    }), 200

@lockers_bp.route('/usage/<int:usage_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_usage(usage_id):
    user_id = get_jwt_identity()
    
    usage = LockerUsage.query.get(usage_id)
    
    if not usage:
        return jsonify({'error': '使用记录不存在'}), 404
    
    if usage.user_id != user_id:
        return jsonify({'error': '没有权限取消此记录'}), 403
    
    usage, error = locker_service.cancel_locker_usage(usage_id=usage_id)
    
    if error:
        return jsonify(error), 400
    
    return jsonify({
        'message': '使用已取消',
        'usage': usage.to_dict(include_locker=True)
    }), 200

@lockers_bp.route('/my-usages', methods=['GET'])
@jwt_required()
def get_my_usages():
    user_id = get_jwt_identity()
    status = request.args.get('status')
    
    usages = locker_service.get_user_lockers(user_id=user_id, status=status)
    
    return jsonify({
        'usages': usages,
        'total': len(usages)
    }), 200

@lockers_bp.route('/init-demo', methods=['POST'])
@jwt_required()
def init_demo_lockers():
    count = locker_service.initialize_demo_lockers()
    
    return jsonify({
        'message': f'成功创建 {count} 个演示快递柜',
        'count': count
    }), 200
