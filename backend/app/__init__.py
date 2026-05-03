from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from config import config

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    CORS(app)
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    from app.routes.auth import auth_bp
    from app.routes.books import books_bp
    from app.routes.courses import courses_bp
    from app.routes.transactions import transactions_bp
    from app.routes.recommendations import recommendations_bp
    from app.routes.lockers import lockers_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(books_bp, url_prefix='/api/books')
    app.register_blueprint(courses_bp, url_prefix='/api/courses')
    app.register_blueprint(transactions_bp, url_prefix='/api/transactions')
    app.register_blueprint(recommendations_bp, url_prefix='/api/recommendations')
    app.register_blueprint(lockers_bp, url_prefix='/api/lockers')
    
    @app.route('/')
    def index():
        return {'message': '校园二手书智能流转平台 API 服务'}
    
    @app.errorhandler(404)
    def not_found(error):
        return {'error': '资源不存在'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {'error': '服务器内部错误'}, 500
    
    return app
