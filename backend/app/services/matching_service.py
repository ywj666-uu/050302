from datetime import datetime
from app import db
from app.models import User, Book, Course, CourseBook, Grade, Transaction, TransactionStatus, BookStatus

class MatchingService:
    def find_junior_students_for_book(self, book, limit=20):
        owner = book.owner
        if not owner:
            return []
        
        junior_students = owner.get_junior_students()
        if not junior_students:
            return []
        
        matched_students = []
        for student in junior_students:
            match_score = self._calculate_match_score(student, book)
            if match_score > 0:
                matched_students.append({
                    'student': student,
                    'match_score': match_score,
                    'reasons': self._get_match_reasons(student, book)
                })
        
        matched_students.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matched_students[:limit]
    
    def _calculate_match_score(self, student, book):
        score = 0
        
        if student.major_id and book.owner and student.major_id == book.owner.major_id:
            score += 30
        
        if student.grade_id and book.owner and student.grade_id:
            student_grade = Grade.query.get(student.grade_id)
            owner_grade = Grade.query.get(book.owner.grade_id)
            if student_grade and owner_grade and student_grade.year > owner_grade.year:
                grade_diff = student_grade.year - owner_grade.year
                score += min(20, grade_diff * 5)
        
        course_books = CourseBook.query.filter_by(book_id=book.id).all()
        if course_books:
            score += 25
            student_courses = Course.query.filter_by(
                major_id=student.major_id,
                grade_id=student.grade_id
            ).all()
            student_course_ids = [c.id for c in student_courses]
            for cb in course_books:
                if cb.course_id in student_course_ids:
                    score += 15
                    break
        
        if student.credit_score and student.credit_score >= 80:
            score += 10
        
        active_transactions = Transaction.query.filter_by(
            buyer_id=student.id,
            status=TransactionStatus.IN_TRANSIT
        ).count()
        if active_transactions == 0:
            score += 5
        
        return score
    
    def _get_match_reasons(self, student, book):
        reasons = []
        
        if student.major_id and book.owner and student.major_id == book.owner.major_id:
            reasons.append('同专业')
        
        if student.grade_id and book.owner and student.grade_id:
            student_grade = Grade.query.get(student.grade_id)
            owner_grade = Grade.query.get(book.owner.grade_id)
            if student_grade and owner_grade and student_grade.year > owner_grade.year:
                reasons.append(f'低年级({student_grade.name})')
        
        course_books = CourseBook.query.filter_by(book_id=book.id).all()
        if course_books:
            student_courses = Course.query.filter_by(
                major_id=student.major_id,
                grade_id=student.grade_id
            ).all()
            student_course_ids = [c.id for c in student_courses]
            for cb in course_books:
                if cb.course_id in student_course_ids:
                    course = Course.query.get(cb.course_id)
                    if course:
                        reasons.append(f'课程需求: {course.name}')
                    break
        
        return reasons
    
    def find_books_for_student_courses(self, student, limit=30):
        if not student.major_id or not student.grade_id:
            return []
        
        student_courses = Course.query.filter_by(
            major_id=student.major_id,
            grade_id=student.grade_id,
            is_active=True
        ).all()
        
        if not student_courses:
            return []
        
        matched_books = []
        seen_book_ids = set()
        
        for course in student_courses:
            course_books = CourseBook.query.filter_by(
                course_id=course.id
            ).order_by(CourseBook.priority).all()
            
            for cb in course_books:
                if cb.book_id in seen_book_ids:
                    continue
                
                available_books = Book.query.filter(
                    Book.isbn == cb.book.isbn if cb.book else None,
                    Book.status == BookStatus.AVAILABLE,
                    Book.owner_id != student.id
                ).limit(10).all()
                
                for book in available_books:
                    if book.id in seen_book_ids:
                        continue
                    
                    match_score = self._calculate_book_match_score(book, student, course)
                    matched_books.append({
                        'book': book,
                        'match_score': match_score,
                        'course': course,
                        'is_required': cb.is_required
                    })
                    seen_book_ids.add(book.id)
        
        matched_books.sort(key=lambda x: (x['is_required'], x['match_score']), reverse=True)
        
        return matched_books[:limit]
    
    def _calculate_book_match_score(self, book, student, course):
        score = 0
        
        if book.condition:
            condition_scores = {
                'NEW': 50,
                'LIKE_NEW': 45,
                'GOOD': 35,
                'FAIR': 25,
                'POOR': 15
            }
            score += condition_scores.get(book.condition, 25)
        
        if book.suggested_price and book.original_price:
            price_ratio = book.suggested_price / book.original_price
            score += int((1 - price_ratio) * 30)
        
        if book.owner:
            if book.owner.credit_score:
                score += min(10, book.owner.credit_score // 10)
        
        if book.view_count:
            score += min(10, book.view_count // 10)
        
        return score
    
    def get_match_statistics(self, book):
        stats = {
            'total_junior_students': 0,
            'matched_students': 0,
            'course_demand_count': 0,
            'similar_books_count': 0
        }
        
        owner = book.owner
        if owner:
            junior_students = owner.get_junior_students()
            stats['total_junior_students'] = len(junior_students)
            
            matched = self.find_junior_students_for_book(book)
            stats['matched_students'] = len(matched)
        
        course_books = CourseBook.query.filter_by(book_id=book.id).all()
        stats['course_demand_count'] = len(course_books)
        
        if book.isbn:
            similar_books = Book.query.filter(
                Book.isbn == book.isbn,
                Book.id != book.id,
                Book.status == BookStatus.AVAILABLE
            ).count()
            stats['similar_books_count'] = similar_books
        
        return stats
