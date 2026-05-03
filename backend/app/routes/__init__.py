from app.routes.auth import auth_bp
from app.routes.books import books_bp
from app.routes.courses import courses_bp
from app.routes.transactions import transactions_bp
from app.routes.recommendations import recommendations_bp
from app.routes.lockers import lockers_bp

__all__ = [
    'auth_bp',
    'books_bp',
    'courses_bp',
    'transactions_bp',
    'recommendations_bp',
    'lockers_bp'
]
