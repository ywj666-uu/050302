from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import Course, CourseBook, Book, Major, Grade

courses_bp = Blueprint('courses', __name__)

@courses_bp.route('/', methods=['GET'])
@jwt_required(optional=True)
def list_courses():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    major_id = request.args.get('major_id', type=int)
    grade_id = request.args.get('grade_id', type=int)
    keyword = request.args.get('keyword')
    
    query = Course.query.filter_by(is_active=True)
    
    if major_id:
        query = query.filter_by(major_id=major_id)
    
    if grade_id:
        query = query.filter_by(grade_id=grade_id)
    
    if keyword:
        query = query.filter(
            db.or_(
                Course.name.contains(keyword),
                Course.code.contains(keyword)
            )
        )
    
    pagination = query.order_by(Course.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'courses': [c.to_dict(include_books=False) for c in pagination.items],
        'total': pagination.total,
        'page': page,
        'per_page': per_page,
        'pages': pagination.pages
    }), 200

@courses_bp.route('/', methods=['POST'])
@jwt_required()
def create_course():
    data = request.get_json()
    
    if not data or 'name' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    course = Course(
        name=data.get('name'),
        code=data.get('code'),
        major_id=data.get('major_id'),
        grade_id=data.get('grade_id'),
        semester=data.get('semester'),
        credit=data.get('credit'),
        description=data.get('description')
    )
    
    db.session.add(course)
    db.session.commit()
    
    return jsonify({
        'message': '课程创建成功',
        'course': course.to_dict()
    }), 201

@courses_bp.route('/<int:course_id>', methods=['GET'])
def get_course(course_id):
    course = Course.query.get(course_id)
    
    if not course:
        return jsonify({'error': '课程不存在'}), 404
    
    return jsonify({
        'course': course.to_dict(include_books=True)
    }), 200

@courses_bp.route('/<int:course_id>', methods=['PUT'])
@jwt_required()
def update_course(course_id):
    course = Course.query.get(course_id)
    
    if not course:
        return jsonify({'error': '课程不存在'}), 404
    
    data = request.get_json()
    
    allowed_fields = ['name', 'code', 'major_id', 'grade_id', 'semester',
                       'credit', 'description', 'is_active']
    
    for field in allowed_fields:
        if field in data:
            setattr(course, field, data[field])
    
    db.session.commit()
    
    return jsonify({
        'message': '更新成功',
        'course': course.to_dict()
    }), 200

@courses_bp.route('/<int:course_id>/books', methods=['POST'])
@jwt_required()
def add_course_book(course_id):
    course = Course.query.get(course_id)
    
    if not course:
        return jsonify({'error': '课程不存在'}), 404
    
    data = request.get_json()
    
    if not data or 'book_id' not in data:
        return jsonify({'error': '缺少必要参数'}), 400
    
    book_id = data.get('book_id')
    book = Book.query.get(book_id)
    
    if not book:
        return jsonify({'error': '书籍不存在'}), 404
    
    existing = CourseBook.query.filter_by(
        course_id=course_id,
        book_id=book_id
    ).first()
    
    if existing:
        return jsonify({'error': '该书籍已关联到此课程'}), 400
    
    course_book = CourseBook(
        course_id=course_id,
        book_id=book_id,
        is_required=data.get('is_required', True),
        priority=data.get('priority', 1)
    )
    
    db.session.add(course_book)
    db.session.commit()
    
    return jsonify({
        'message': '关联成功',
        'course_book': course_book.to_dict()
    }), 201

@courses_bp.route('/<int:course_id>/books/<int:course_book_id>', methods=['DELETE'])
@jwt_required()
def remove_course_book(course_id, course_book_id):
    course_book = CourseBook.query.filter_by(
        id=course_book_id,
        course_id=course_id
    ).first()
    
    if not course_book:
        return jsonify({'error': '关联不存在'}), 404
    
    db.session.delete(course_book)
    db.session.commit()
    
    return jsonify({
        'message': '移除成功'
    }), 200

@courses_bp.route('/majors', methods=['GET'])
def list_majors():
    majors = Major.query.all()
    return jsonify({
        'majors': [m.to_dict() for m in majors]
    }), 200

@courses_bp.route('/grades', methods=['GET'])
def list_grades():
    grades = Grade.query.order_by(Grade.year.desc()).all()
    return jsonify({
        'grades': [g.to_dict() for g in grades]
    }), 200

@courses_bp.route('/my', methods=['GET'])
@jwt_required()
def get_my_courses():
    user_id = get_jwt_identity()
    
    from app.models import User
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    
    if not user.major_id or not user.grade_id:
        return jsonify({'courses': [], 'message': '请先完善专业和年级信息'}), 200
    
    courses = Course.query.filter_by(
        major_id=user.major_id,
        grade_id=user.grade_id,
        is_active=True
    ).all()
    
    return jsonify({
        'courses': [c.to_dict(include_books=True) for c in courses]
    }), 200
