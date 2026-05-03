from datetime import datetime, timedelta
from collections import defaultdict
from app import db
from app.models import User, Book, UserBookHistory, InteractionType, BookSimilarity, Transaction, BookStatus

class RecommendationService:
    def recommend_by_history(self, user_id, limit=10):
        user = User.query.get(user_id)
        if not user:
            return []
        
        history = UserBookHistory.query.filter_by(
            user_id=user_id
        ).order_by(UserBookHistory.created_at.desc()).limit(50).all()
        
        if not history:
            return self._get_default_recommendations(limit)
        
        book_scores = defaultdict(float)
        interaction_weights = {
            InteractionType.BUY: 5.0,
            InteractionType.RENT: 4.0,
            InteractionType.FAVORITE: 3.0,
            InteractionType.VIEW: 1.0,
            InteractionType.SEARCH: 0.5
        }
        
        for h in history:
            weight = interaction_weights.get(h.interaction_type, 1.0)
            
            days_ago = (datetime.utcnow() - h.created_at).days
            time_decay = max(0.3, 1.0 - days_ago * 0.01)
            
            if h.book:
                similarities = BookSimilarity.query.filter_by(
                    book_id=h.book_id
                ).order_by(BookSimilarity.similarity_score.desc()).limit(20).all()
                
                for sim in similarities:
                    book_scores[sim.similar_book_id] += weight * time_decay * sim.similarity_score
                
                book_scores[h.book_id] = 0
        
        user_book_ids = set(h.book_id for h in history)
        for book_id in user_book_ids:
            book_scores[book_id] = 0
        
        sorted_books = sorted(book_scores.items(), key=lambda x: x[1], reverse=True)
        
        recommendations = []
        seen_ids = set()
        
        for book_id, score in sorted_books:
            if len(recommendations) >= limit:
                break
            if book_id in seen_ids:
                continue
            
            book = Book.query.filter_by(
                id=book_id,
                status=BookStatus.AVAILABLE
            ).first()
            
            if book and book.owner_id != user_id:
                recommendations.append({
                    'book': book,
                    'score': score,
                    'reason': '基于您的浏览历史推荐'
                })
                seen_ids.add(book_id)
        
        if len(recommendations) < limit:
            default_recs = self._get_default_recommendations(limit - len(recommendations))
            for rec in default_recs:
                if rec['book'].id not in seen_ids:
                    recommendations.append(rec)
                    seen_ids.add(rec['book'].id)
        
        return recommendations
    
    def recommend_by_course(self, user_id, limit=10):
        user = User.query.get(user_id)
        if not user or not user.major_id or not user.grade_id:
            return []
        
        from app.models import Course, CourseBook
        
        courses = Course.query.filter_by(
            major_id=user.major_id,
            grade_id=user.grade_id,
            is_active=True
        ).all()
        
        if not courses:
            return []
        
        recommendations = []
        seen_ids = set()
        
        for course in courses:
            course_books = CourseBook.query.filter_by(
                course_id=course.id
            ).order_by(CourseBook.priority).all()
            
            for cb in course_books:
                if cb.book_id in seen_ids:
                    continue
                
                available_books = Book.query.filter(
                    Book.isbn == cb.book.isbn if cb.book else None,
                    Book.status == BookStatus.AVAILABLE,
                    Book.owner_id != user_id
                ).limit(5).all()
                
                for book in available_books:
                    if book.id in seen_ids:
                        continue
                    
                    recommendations.append({
                        'book': book,
                        'score': 1.0 if cb.is_required else 0.7,
                        'reason': f'课程《{course.name}》推荐教材',
                        'course': course.name,
                        'is_required': cb.is_required
                    })
                    seen_ids.add(book.id)
                    
                    if len(recommendations) >= limit:
                        break
                
                if len(recommendations) >= limit:
                    break
            
            if len(recommendations) >= limit:
                break
        
        return recommendations
    
    def recommend_similar_books(self, book_id, limit=10):
        book = Book.query.get(book_id)
        if not book:
            return []
        
        recommendations = []
        seen_ids = {book_id}
        
        similarities = BookSimilarity.query.filter_by(
            book_id=book_id
        ).order_by(BookSimilarity.similarity_score.desc()).limit(limit * 2).all()
        
        for sim in similarities:
            if sim.similar_book_id in seen_ids:
                continue
            
            similar_book = Book.query.filter_by(
                id=sim.similar_book_id,
                status=BookStatus.AVAILABLE
            ).first()
            
            if similar_book:
                recommendations.append({
                    'book': similar_book,
                    'score': sim.similarity_score,
                    'reason': '相似书籍推荐',
                    'similarity_type': sim.similarity_type
                })
                seen_ids.add(similar_book_id)
                
                if len(recommendations) >= limit:
                    break
        
        if len(recommendations) < limit and book.isbn:
            same_isbn_books = Book.query.filter(
                Book.isbn == book.isbn,
                Book.id != book_id,
                Book.status == BookStatus.AVAILABLE
            ).limit(limit - len(recommendations)).all()
            
            for same_book in same_isbn_books:
                if same_book.id not in seen_ids:
                    recommendations.append({
                        'book': same_book,
                        'score': 0.9,
                        'reason': '相同ISBN书籍'
                    })
                    seen_ids.add(same_book.id)
        
        return recommendations
    
    def recommend_popular_books(self, limit=10, days=30):
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        from sqlalchemy import func, desc
        
        popular_books = db.session.query(
            UserBookHistory.book_id,
            func.count(UserBookHistory.id).label('interaction_count')
        ).filter(
            UserBookHistory.created_at >= cutoff_date,
            UserBookHistory.interaction_type.in_([
                InteractionType.VIEW,
                InteractionType.FAVORITE,
                InteractionType.RENT,
                InteractionType.BUY
            ])
        ).group_by(
            UserBookHistory.book_id
        ).order_by(
            desc('interaction_count')
        ).limit(limit * 2).all()
        
        recommendations = []
        seen_ids = set()
        
        for book_id, count in popular_books:
            if book_id in seen_ids:
                continue
            
            book = Book.query.filter_by(
                id=book_id,
                status=BookStatus.AVAILABLE
            ).first()
            
            if book:
                recommendations.append({
                    'book': book,
                    'score': count,
                    'reason': '热门推荐',
                    'interaction_count': count
                })
                seen_ids.add(book_id)
                
                if len(recommendations) >= limit:
                    break
        
        if len(recommendations) < limit:
            default_recs = self._get_default_recommendations(limit - len(recommendations))
            for rec in default_recs:
                if rec['book'].id not in seen_ids:
                    recommendations.append(rec)
                    seen_ids.add(rec['book'].id)
        
        return recommendations
    
    def _get_default_recommendations(self, limit=10):
        books = Book.query.filter_by(
            status=BookStatus.AVAILABLE
        ).order_by(
            Book.created_at.desc()
        ).limit(limit * 2).all()
        
        recommendations = []
        for book in books[:limit]:
            recommendations.append({
                'book': book,
                'score': 0.5,
                'reason': '新书推荐'
            })
        
        return recommendations
    
    def record_interaction(self, user_id, book_id, interaction_type, **kwargs):
        history = UserBookHistory(
            user_id=user_id,
            book_id=book_id,
            interaction_type=interaction_type,
            rating=kwargs.get('rating'),
            review=kwargs.get('review'),
            duration=kwargs.get('duration')
        )
        db.session.add(history)
        
        if interaction_type in [InteractionType.VIEW]:
            book = Book.query.get(book_id)
            if book:
                book.view_count = (book.view_count or 0) + 1
        
        db.session.commit()
        return history
    
    def update_book_similarity(self, book_id, similar_book_id, score, similarity_type='content'):
        existing = BookSimilarity.query.filter_by(
            book_id=book_id,
            similar_book_id=similar_book_id
        ).first()
        
        if existing:
            existing.similarity_score = score
            existing.similarity_type = similarity_type
        else:
            similarity = BookSimilarity(
                book_id=book_id,
                similar_book_id=similar_book_id,
                similarity_score=score,
                similarity_type=similarity_type
            )
            db.session.add(similarity)
        
        db.session.commit()
