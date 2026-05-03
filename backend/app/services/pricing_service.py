from datetime import datetime
from flask import current_app
from app.models.book import BookCondition

class PricingService:
    def __init__(self, app=None):
        self.depreciation_rate = 0.8
        self.min_price_rate = 0.2
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        self.depreciation_rate = app.config.get('PRICE_DEPRECIATION_RATE', 0.8)
        self.min_price_rate = app.config.get('MIN_PRICE_RATE', 0.2)
    
    def get_condition_factor(self, condition):
        condition_factors = {
            BookCondition.NEW: 1.0,
            BookCondition.LIKE_NEW: 0.9,
            BookCondition.GOOD: 0.7,
            BookCondition.FAIR: 0.5,
            BookCondition.POOR: 0.3
        }
        return condition_factors.get(condition, 0.5)
    
    def calculate_age_factor(self, publish_year):
        if not publish_year:
            return 1.0
        
        try:
            current_year = datetime.now().year
            years_old = current_year - int(publish_year)
            
            if years_old <= 0:
                return 1.0
            elif years_old <= 1:
                return 0.95
            elif years_old <= 2:
                return 0.85
            elif years_old <= 3:
                return 0.75
            elif years_old <= 5:
                return 0.6
            else:
                return max(0.4, 1.0 - years_old * 0.05)
        except:
            return 1.0
    
    def calculate_demand_factor(self, book, course_demand_count=0, similar_books_count=0):
        base_demand = 1.0
        
        if course_demand_count > 0:
            course_factor = min(1.5, 1.0 + course_demand_count * 0.1)
            base_demand *= course_factor
        
        if similar_books_count > 0:
            supply_factor = max(0.7, 1.0 - similar_books_count * 0.05)
            base_demand *= supply_factor
        
        return base_demand
    
    def calculate_suggested_price(self, book, additional_factors=None):
        if not book.original_price or book.original_price <= 0:
            return None, None
        
        condition_factor = self.get_condition_factor(book.condition)
        
        publish_year = None
        if book.publish_date:
            try:
                publish_year = int(book.publish_date[:4])
            except:
                pass
        
        age_factor = self.calculate_age_factor(publish_year)
        
        demand_factor = 1.0
        if additional_factors:
            course_demand = additional_factors.get('course_demand_count', 0)
            similar_books = additional_factors.get('similar_books_count', 0)
            demand_factor = self.calculate_demand_factor(book, course_demand, similar_books)
        
        base_price = book.original_price * condition_factor * age_factor * demand_factor
        
        depreciation_factor = 1.0
        max_depreciation_cycles = 3
        for _ in range(max_depreciation_cycles):
            if base_price * depreciation_factor < book.original_price * self.min_price_rate:
                break
            depreciation_factor *= self.depreciation_rate
        
        suggested_price = max(
            base_price * depreciation_factor,
            book.original_price * self.min_price_rate
        )
        
        suggested_price = round(suggested_price, 2)
        
        rental_price = round(suggested_price * 0.3, 2)
        if rental_price < 1.0:
            rental_price = 1.0
        
        return suggested_price, rental_price
    
    def get_price_breakdown(self, book, additional_factors=None):
        suggested_price, rental_price = self.calculate_suggested_price(book, additional_factors)
        
        breakdown = {
            'original_price': book.original_price,
            'suggested_price': suggested_price,
            'rental_price': rental_price,
            'condition': book.condition.value if book.condition else None,
            'condition_factor': self.get_condition_factor(book.condition),
            'factors': []
        }
        
        breakdown['factors'].append({
            'name': '新旧程度',
            'value': self.get_condition_factor(book.condition),
            'description': f"书籍状态为{book.condition.value if book.condition else '未知'}"
        })
        
        if book.publish_date:
            publish_year = None
            try:
                publish_year = int(book.publish_date[:4])
                age_factor = self.calculate_age_factor(publish_year)
                breakdown['factors'].append({
                    'name': '出版年份',
                    'value': age_factor,
                    'description': f"出版于{book.publish_date}年"
                })
            except:
                pass
        
        if additional_factors:
            course_demand = additional_factors.get('course_demand_count', 0)
            if course_demand > 0:
                breakdown['factors'].append({
                    'name': '课程需求',
                    'value': '高',
                    'description': f"有{course_demand}门课程需要此教材"
                })
        
        breakdown['savings'] = {
            'percentage': round((1 - suggested_price / book.original_price) * 100, 1) if book.original_price else 0,
            'amount': round(book.original_price - suggested_price, 2) if book.original_price else 0
        }
        
        return breakdown
    
    def calculate_rental_deposit(self, book, rental_days=30):
        if not book.original_price:
            return 0.0
        
        base_deposit = book.original_price * 0.5
        
        if rental_days > 60:
            base_deposit *= 1.2
        elif rental_days > 30:
            base_deposit *= 1.1
        
        return round(base_deposit, 2)
