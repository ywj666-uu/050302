from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app import db
from app.models import User
from app.services.wechat_service import WeChatService

auth_bp = Blueprint('auth', __name__)

wechat_service = WeChatService()

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or 'code' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    code = data.get('code')
    
    wechat_service.init_app(current_app)
    session_data, error = wechat_service.code2session(code)
    
    if error:
        return jsonify({'error': error.get('error', '登录失败')}), 400
    
    openid = session_data.get('openid')
    session_key = session_data.get('session_key')
    
    if not openid:
        return jsonify({'error': '获取openid失败'}), 400
    
    user = User.query.filter_by(openid=openid).first()
    
    is_new_user = False
    if not user:
        user = User(
            openid=openid,
            nickname=data.get('nickname'),
            avatar_url=data.get('avatar_url')
        )
        db.session.add(user)
        db.session.commit()
        is_new_user = True
    
    user.last_login_at = datetime.utcnow()
    db.session.commit()
    
    access_token = create_access_token(
        identity=user.id,
        expires_delta=timedelta(days=7)
    )
    
    return jsonify({
        'access_token': access_token,
        'user': user.to_dict(include_sensitive=False),
        'is_new_user': is_new_user,
        'session_key': session_key
    }), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    return jsonify({
        'user': user.to_dict(include_sensitive=True)
    }), 200

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    data = request.get_json()
    
    allowed_fields = ['nickname', 'avatar_url', 'phone', 'email', 
                       'student_id', 'real_name', 'major_id', 'grade_id']
    
    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])
    
    if 'student_id' in data and 'real_name' in data:
        user.is_verified = True
    
    db.session.commit()
    
    return jsonify({
        'message': '更新成功',
        'user': user.to_dict(include_sensitive=True)
    }), 200

@auth_bp.route('/verify', methods=['POST'])
@jwt_required()
def verify_student():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    data = request.get_json()
    
    student_id = data.get('student_id')
    real_name = data.get('real_name')
    
    if not student_id or not real_name:
        return jsonify({'error': '学号和姓名不能为空'}), 400
    
    existing = User.query.filter(
        User.student_id == student_id,
        User.id != user_id
    ).first()
    
    if existing:
        return jsonify({'error': '该学号已被绑定'}), 400
    
    user.student_id = student_id
    user.real_name = real_name
    user.is_verified = True
    
    db.session.commit()
    
    return jsonify({
        'message': '认证成功',
        'user': user.to_dict(include_sensitive=True)
    }), 200

@auth_bp.route('/check', methods=['GET'])
@jwt_required()
def check_auth():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    return jsonify({
        'valid': True,
        'user_id': user_id,
        'is_verified': user.is_verified
    }), 200
