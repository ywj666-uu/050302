from app.models.user import User, Major, Grade
from app.models.book import Book, BookCondition
from app.models.course import Course, CourseBook
from app.models.transaction import Transaction, TransactionStatus
from app.models.locker import Locker, LockerUsage
from app.models.recommendation import UserBookHistory, BookSimilarity

__all__ = [
    'User', 'Major', 'Grade',
    'Book', 'BookCondition',
    'Course', 'CourseBook',
    'Transaction', 'TransactionStatus',
    'Locker', 'LockerUsage',
    'UserBookHistory', 'BookSimilarity'
]
