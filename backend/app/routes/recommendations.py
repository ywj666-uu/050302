from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Book, User, InteractionType
from app.services.recommendation_service import RecommendationService
from app.services.matching_service import MatchingService

recommendations_bp = Blueprint('recommendations', __name__)

rec_service = RecommendationService()
matching_service = MatchingService()

@recommendations_bp.route('/for-me', methods=['GET'])
@jwt_required()
def get_personal_recommendations():
    user_id = get_jwt_identity()
    limit = request.args.get('limit', 10, type=int)
    
    history_recommendations = rec_service.recommend_by_history(user_id, limit=limit)
    
    course_recommendations = rec_service.recommend_by_course(user_id, limit=limit)
    
    seen_ids = set()
    combined = []
    
    for rec in course_recommendations:
        if rec['book'].id not in seen_ids:
            rec['priority'] = 'high'
            combined.append(rec)
            seen_ids.add(rec['book'].id)
    
    for rec in history_recommendations:
        if rec['book'].id not in seen_ids:
            rec['priority'] = 'medium'
            combined.append(rec)
            seen_ids.add(rec['book'].id)
    
    if len(combined) < limit:
        popular = rec_service.recommend_popular_books(limit=limit - len(combined))
        for rec in popular:
            if rec['book'].id not in seen_ids and rec['book'].owner_id != user_id:
                rec['priority'] = 'low'
                combined.append(rec)
                seen_ids.add(rec['book'].id)
    
    result = []
    for rec in combined[:limit]:
        item = {
            'book': rec['book'].to_dict(include_owner=True),
            'score': rec['score'],
            'reason': rec['reason'],
            'priority': rec.get('priority', 'low')
        }
        if 'course' in rec:
            item['course'] = rec['course']
        if 'is_required' in rec:
            item['is_required'] = rec['is_required']
        result.append(item)
    
    return jsonify({
        'recommendations': result,
        'total': len(result)
    }), 200

@recommendations_bp.route('/course-books', methods=['GET'])
@jwt_required()
def get_course_book_recommendations():
    user_id = get_jwt_identity()
    limit = request.args.get('limit', 20, type=int)
    
    recommendations = matching_service.find_books_for_student_courses(
        User.query.get(user_id), limit=limit
    )
    
    result = []
    for rec in recommendations:
        result.append({
            'book': rec['book'].to_dict(include_owner=True),
            'match_score': rec['match_score'],
            'course': rec['course'].to_dict() if rec['course'] else None,
            'is_required': rec['is_required']
        })
    
    required_books = [r for r in result if r['is_required']]
    optional_books = [r for r in result if not r['is_required']]
    
    return jsonify({
        'required_books': required_books,
        'optional_books': optional_books,
        'total': len(result)
    }), 200

@recommendations_bp.route('/similar/<int:book_id>', methods=['GET'])
def get_similar_books(book_id):
    limit = request.args.get('limit', 10, type=int)
    
    recommendations = rec_service.recommend_similar_books(book_id, limit=limit)
    
    result = []
    for rec in recommendations:
        result.append({
            'book': rec['book'].to_dict(include_owner=True),
            'score': rec['score'],
            'reason': rec['reason'],
            'similarity_type': rec.get('similarity_type')
        })
    
    return jsonify({
        'similar_books': result,
        'total': len(result)
    }), 200

@recommendations_bp.route('/popular', methods=['GET'])
def get_popular_books():
    limit = request.args.get('limit', 10, type=int)
    days = request.args.get('days', 30, type=int)
    
    recommendations = rec_service.recommend_popular_books(limit=limit, days=days)
    
    result = []
    for rec in recommendations:
        result.append({
            'book': rec['book'].to_dict(include_owner=True),
            'interaction_count': rec.get('interaction_count', 0),
            'score': rec['score']
        })
    
    return jsonify({
        'popular_books': result,
        'total': len(result),
        'days': days
    }), 200

@recommendations_bp.route('/history', methods=['POST'])
@jwt_required()
def record_interaction():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'book_id' not in data or 'interaction_type' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    book_id = data.get('book_id')
    interaction_type_str = data.get('interaction_type').upper()
    
    try:
        interaction_type = InteractionType[interaction_type_str]
    except KeyError:
        return jsonify({'error': '无效的交互类型'}), 400
    
    from app.models import Book
    book = Book.query.get(book_id)
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    history = rec_service.record_interaction(
        user_id=user_id,
        book_id=book_id,
        interaction_type=interaction_type,
        rating=data.get('rating'),
        review=data.get('review'),
        duration=data.get('duration')
    )
    
    return jsonify({
        'message': '记录成功',
        'history': history.to_dict()
    }), 201

@recommendations_bp.route('/my-history', methods=['GET'])
@jwt_required()
def get_my_history():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    interaction_type = request.args.get('type')
    
    from app.models import UserBookHistory
    
    query = UserBookHistory.query.filter_by(user_id=user_id)
    
    if interaction_type:
        try:
            type_enum = InteractionType[interaction_type.upper()]
            query = query.filter_by(interaction_type=type_enum)
        except KeyError:
            pass
    
    pagination = query.order_by(UserBookHistory.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'history': [h.to_dict() for h in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200
