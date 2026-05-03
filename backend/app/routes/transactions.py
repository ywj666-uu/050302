from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app import db
from app.models import Transaction, TransactionType, TransactionStatus, Book, BookStatus, User

transactions_bp = Blueprint('transactions', __name__)

@transactions_bp.route('/', methods=['GET'])
@jwt_required()
def list_transactions():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    role = request.args.get('role')
    status = request.args.get('status')
    
    query = Transaction.query
    
    if role == 'buyer':
        query = query.filter_by(buyer_id=user_id)
    elif role == 'seller':
        query = query.filter_by(seller_id=user_id)
    else:
        query = query.filter(
            db.or_(Transaction.buyer_id == user_id, Transaction.seller_id == user_id)
        )
    
    if status:
        try:
            status_enum = TransactionStatus[status.upper()]
            query = query.filter_by(status=status_enum)
        except KeyError:
            pass
    
    pagination = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'transactions': [t.to_dict(include_details=True) for t in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@transactions_bp.route('/', methods=['POST'])
@jwt_required()
def create_transaction():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'book_id' not in data or 'type' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    book_id = data.get('book_id')
    type_str = data.get('type').upper()
    
    try:
        transaction_type = TransactionType[type_str]
    except KeyError:
        return jsonify({'error': '无效的交易类型'}), 400
    
    book = Book.query.get(book_id)
    
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    if book.owner_id == user_id:
        return jsonify({'error': '不能购买/借阅自己的书籍'}), 400
    
    if book.status != BookStatus.AVAILABLE:
        return jsonify({'error': '书籍当前不可用'}), 400
    
    if transaction_type == TransactionType.SALE and not book.can_sell:
        return jsonify({'error': '该书籍不支持出售'}), 400
    
    if transaction_type == TransactionType.RENTAL and not book.can_rent:
        return jsonify({'error': '该书籍不支持借阅'}), 400
    
    transaction = Transaction()
    transaction.transaction_no = transaction.generate_transaction_no()
    transaction.type = transaction_type
    transaction.book_id = book_id
    transaction.seller_id = book.owner_id
    transaction.buyer_id = user_id
    transaction.status = TransactionStatus.PENDING
    
    if transaction_type == TransactionType.SALE:
        transaction.price = book.suggested_price or data.get('price')
    else:
        transaction.price = book.rental_price or data.get('price', 5.0)
        transaction.deposit = data.get('deposit', book.original_price * 0.5 if book.original_price else 50.0)
        transaction.rental_days = data.get('rental_days', 30)
    
    db.session.add(transaction)
    
    book.status = BookStatus.RESERVED
    
    db.session.commit()
    
    return jsonify({
        'message': '交易创建成功',
        'transaction': transaction.to_dict(include_details=True)
    }), 201

@transactions_bp.route('/<int:transaction_id>', methods=['GET'])
@jwt_required()
def get_transaction(transaction_id):
    user_id = get_jwt_identity()
    
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return jsonify({'error': '交易不存在'}), 404
    
    if transaction.buyer_id != user_id and transaction.seller_id != user_id:
        return jsonify({'error': '没有权限查看此交易'}), 403
    
    return jsonify({
        'transaction': transaction.to_dict(include_details=True)
    }), 200

@transactions_bp.route('/<int:transaction_id>/confirm', methods=['POST'])
@jwt_required()
def confirm_transaction(transaction_id):
    user_id = get_jwt_identity()
    
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return jsonify({'error': '交易不存在'}), 404
    
    if transaction.status != TransactionStatus.PENDING:
        return jsonify({'error': '当前状态无法确认'}), 400
    
    if transaction.seller_id == user_id:
        transaction.seller_confirm_at = datetime.utcnow()
        transaction.status = TransactionStatus.CONFIRMED
        
        if transaction.buyer_confirm_at:
            transaction.status = TransactionStatus.PICKUP_READY
    
    elif transaction.buyer_id == user_id:
        transaction.buyer_confirm_at = datetime.utcnow()
        
        if transaction.seller_confirm_at:
            transaction.status = TransactionStatus.PICKUP_READY
    else:
        return jsonify({'error': '没有权限操作此交易'}), 403
    
    db.session.commit()
    
    return jsonify({
        'message': '确认成功',
        'transaction': transaction.to_dict(include_details=True)
    }), 200

@transactions_bp.route('/<int:transaction_id>/complete', methods=['POST'])
@jwt_required()
def complete_transaction(transaction_id):
    user_id = get_jwt_identity()
    
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return jsonify({'error': '交易不存在'}), 404
    
    if transaction.buyer_id != user_id:
        return jsonify({'error': '只有买家可以确认完成'}), 403
    
    if transaction.status not in [TransactionStatus.PICKUP_READY, TransactionStatus.IN_TRANSIT]:
        return jsonify({'error': '当前状态无法完成'}), 400
    
    transaction.status = TransactionStatus.COMPLETED
    
    if transaction.type == TransactionType.SALE:
        book = transaction.book
        if book:
            book.status = BookStatus.SOLD
    
    db.session.commit()
    
    from app.services.recommendation_service import RecommendationService, InteractionType
    rec_service = RecommendationService()
    
    interaction_type = InteractionType.BUY if transaction.type == TransactionType.SALE else InteractionType.RENT
    rec_service.record_interaction(
        user_id=transaction.buyer_id,
        book_id=transaction.book_id,
        interaction_type=interaction_type
    )
    
    return jsonify({
        'message': '交易完成',
        'transaction': transaction.to_dict(include_details=True)
    }), 200

@transactions_bp.route('/<int:transaction_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_transaction(transaction_id):
    user_id = get_jwt_identity()
    
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return jsonify({'error': '交易不存在'}), 404
    
    if transaction.buyer_id != user_id and transaction.seller_id != user_id:
        return jsonify({'error': '没有权限操作此交易'}), 403
    
    if transaction.status in [TransactionStatus.COMPLETED, TransactionStatus.CANCELLED]:
        return jsonify({'error': '当前状态无法取消'}), 400
    
    transaction.status = TransactionStatus.CANCELLED
    
    book = transaction.book
    if book and book.status == BookStatus.RESERVED:
        book.status = BookStatus.AVAILABLE
    
    db.session.commit()
    
    return jsonify({
        'message': '交易已取消',
        'transaction': transaction.to_dict(include_details=True)
    }), 200

@transactions_bp.route('/<int:transaction_id>/dispute', methods=['POST'])
@jwt_required()
def raise_dispute(transaction_id):
    user_id = get_jwt_identity()
    
    transaction = Transaction.query.get(transaction_id)
    
    if not transaction:
        return jsonify({'error': '交易不存在'}), 404
    
    if transaction.buyer_id != user_id and transaction.seller_id != user_id:
        return jsonify({'error': '没有权限操作此交易'}), 403
    
    if transaction.status == TransactionStatus.COMPLETED:
        return jsonify({'error': '交易已完成，无法发起纠纷'}), 400
    
    data = request.get_json()
    notes = data.get('notes', '')
    
    transaction.status = TransactionStatus.DISPUTED
    transaction.notes = notes
    
    db.session.commit()
    
    return jsonify({
        'message': '纠纷已提交',
        'transaction': transaction.to_dict(include_details=True)
    }), 200
