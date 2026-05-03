import os
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import Book, BookStatus, BookCondition, User, Major, Grade, Course, CourseBook
from app.services.ocr_service import OCRService
from app.services.pricing_service import PricingService
from app.services.matching_service import MatchingService

books_bp = Blueprint('books', __name__)

ocr_service = OCRService()
pricing_service = PricingService()
matching_service = MatchingService()

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@books_bp.route('/ocr/recognize', methods=['POST'])
@jwt_required()
def ocr_recognize():
    if 'image' not in request.files:
        return jsonify({'error': '没有上传图片'}), 400
    
    file = request.files['image']
    
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400
    
    if file and allowed_file(file.filename):
        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S%f')
        filename = secure_filename(f"{timestamp}_{file.filename}")
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        ocr_service.init_app(current_app)
        result = ocr_service.recognize_book_cover(filepath)
        
        enhanced = ocr_service.enhance_result(result)
        
        return jsonify({
            'message': '识别成功',
            'data': enhanced,
            'image_path': filepath
        }), 200
    
    return jsonify({'error': '不支持的文件格式'}), 400

@books_bp.route('/price/calculate', methods=['POST'])
@jwt_required()
def calculate_price():
    data = request.get_json()
    
    if not data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    class TempBook:
        def __init__(self, **kwargs):
            self.original_price = kwargs.get('original_price')
            self.condition = kwargs.get('condition')
            self.publish_date = kwargs.get('publish_date')
            self.isbn = kwargs.get('isbn')
    
    condition_str = data.get('condition', 'GOOD')
    try:
        condition = BookCondition[condition_str.upper()]
    except KeyError:
        condition = BookCondition.GOOD
    
    temp_book = TempBook(
        original_price=data.get('original_price'),
        condition=condition,
        publish_date=data.get('publish_date'),
        isbn=data.get('isbn')
    )
    
    additional_factors = {
        'course_demand_count': data.get('course_demand_count', 0),
        'similar_books_count': data.get('similar_books_count', 0)
    }
    
    pricing_service.init_app(current_app)
    breakdown = pricing_service.get_price_breakdown(temp_book, additional_factors)
    
    return jsonify({
        'message': '价格计算成功',
        'data': breakdown
    }), 200

@books_bp.route('/', methods=['GET'])
def list_books():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    category = request.args.get('category')
    keyword = request.args.get('keyword')
    owner_id = request.args.get('owner_id', type=int)
    major_id = request.args.get('major_id', type=int)
    grade_id = request.args.get('grade_id', type=int)
    
    query = Book.query.filter(Book.status != BookStatus.REMOVED)
    
    if status:
        try:
            status_enum = BookStatus[status.upper()]
            query = query.filter_by(status=status_enum)
        except KeyError:
            pass
    
    if category:
        query = query.filter(Book.category == category)
    
    if keyword:
        query = query.filter(
            db.or_(
                Book.title.contains(keyword),
                Book.author.contains(keyword),
                Book.publisher.contains(keyword),
                Book.isbn.contains(keyword)
            )
        )
    
    if owner_id:
        query = query.filter_by(owner_id=owner_id)
    
    if major_id or grade_id:
        from app.models import CourseBook, Course
        subquery = db.session.query(CourseBook.book_id).join(Course)
        if major_id:
            subquery = subquery.filter(Course.major_id == major_id)
        if grade_id:
            subquery = subquery.filter(Course.grade_id == grade_id)
        query = query.filter(Book.id.in_(subquery))
    
    pagination = query.order_by(Book.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'books': [b.to_dict(include_owner=True) for b in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@books_bp.route('/', methods=['POST'])
@jwt_required()
def create_book():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'title' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    condition_str = data.get('condition', 'GOOD')
    try:
        condition = BookCondition[condition_str.upper()]
    except KeyError:
        condition = BookCondition.GOOD
    
    book = Book(
        title=data.get('title'),
        subtitle=data.get('subtitle'),
        author=data.get('author'),
        publisher=data.get('publisher'),
        publish_date=data.get('publish_date'),
        edition=data.get('edition'),
        isbn=data.get('isbn'),
        original_price=data.get('original_price'),
        condition=condition,
        condition_description=data.get('condition_description'),
        cover_image=data.get('cover_image'),
        images=data.get('images'),
        category=data.get('category'),
        tags=data.get('tags'),
        description=data.get('description'),
        owner_id=user_id,
        can_sell=data.get('can_sell', True),
        can_rent=data.get('can_rent', True)
    )
    
    if book.original_price:
        pricing_service.init_app(current_app)
        suggested_price, rental_price = pricing_service.calculate_suggested_price(book)
        book.suggested_price = suggested_price
        book.rental_price = rental_price
    
    db.session.add(book)
    db.session.commit()
    
    matching_stats = matching_service.get_match_statistics(book)
    
    return jsonify({
        'message': '书籍上传成功',
        'book': book.to_dict(),
        'matching_stats': matching_stats
    }), 201

@books_bp.route('/<int:book_id>', methods=['GET'])
def get_book(book_id):
    book = Book.query.get(book_id)
    
    if not book or book.status == BookStatus.REMOVED:
        return jsonify({'error': '书籍不存在'}), 404
    
    from app.services.recommendation_service import RecommendationService, InteractionType
    from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
    try:
        verify_jwt_in_request()
        user_id = get_jwt_identity()
        
        rec_service = RecommendationService()
        rec_service.record_interaction(user_id, book_id, InteractionType.VIEW)
    except:
        pass
    
    book.view_count = (book.view_count or 0) + 1
    db.session.commit()
    
    matching_stats = matching_service.get_match_statistics(book)
    
    return jsonify({
        'book': book.to_dict(include_owner=True),
        'matching_stats': matching_stats
    }), 200

@books_bp.route('/<int:book_id>', methods=['PUT'])
@jwt_required()
def update_book(book_id):
    user_id = get_jwt_identity()
    book = Book.query.get(book_id)
    
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    if book.owner_id != user_id:
        return jsonify({'error': '没有权限修改此书籍'}), 403
    
    data = request.get_json()
    
    allowed_fields = ['title', 'subtitle', 'author', 'publisher', 'publish_date',
                       'edition', 'isbn', 'original_price', 'condition_description',
                       'cover_image', 'images', 'category', 'tags', 'description',
                       'can_sell', 'can_rent']
    
    for field in allowed_fields:
        if field in data:
            setattr(book, field, data[field])
    
    if 'condition' in data:
        try:
            book.condition = BookCondition[data['condition'].upper()]
        except KeyError:
            pass
    
    if 'original_price' in data or 'condition' in data:
        pricing_service.init_app(current_app)
        suggested_price, rental_price = pricing_service.calculate_suggested_price(book)
        book.suggested_price = suggested_price
        book.rental_price = rental_price
    
    db.session.commit()
    
    return jsonify({
        'message': '更新成功',
        'book': book.to_dict()
    }), 200

@books_bp.route('/<int:book_id>', methods=['DELETE'])
@jwt_required()
def delete_book(book_id):
    user_id = get_jwt_identity()
    book = Book.query.get(book_id)
    
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    if book.owner_id != user_id:
        return jsonify({'error': '没有权限删除此书籍'}), 403
    
    if book.status not in [BookStatus.AVAILABLE, BookStatus.RESERVED]:
        return jsonify({'error': '当前状态无法删除'}), 400
    
    book.status = BookStatus.REMOVED
    db.session.commit()
    
    return jsonify({
        'message': '删除成功'
    }), 200

@books_bp.route('/<int:book_id>/matches', methods=['GET'])
@jwt_required()
def get_book_matches(book_id):
    user_id = get_jwt_identity()
    book = Book.query.get(book_id)
    
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    if book.owner_id != user_id:
        return jsonify({'error': '没有权限查看匹配'}), 403
    
    limit = request.args.get('limit', 20, type=int)
    
    matches = matching_service.find_junior_students_for_book(book, limit=limit)
    
    result = []
    for match in matches:
        result.append({
            'student': match['student'].to_dict(),
            'match_score': match['match_score'],
            'reasons': match['reasons']
        })
    
    return jsonify({
        'matches': result,
        'total': len(result)
    }), 200
