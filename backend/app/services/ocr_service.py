import os
import re
from aip import AipOcr
from flask import current_app

class OCRService:
    def __init__(self, app=None):
        self.client = None
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        app_id = app.config.get('BAIDU_OCR_APP_ID')
        api_key = app.config.get('BAIDU_OCR_API_KEY')
        secret_key = app.config.get('BAIDU_OCR_SECRET_KEY')
        
        if app_id and api_key and secret_key:
            self.client = AipOcr(app_id, api_key, secret_key)
    
    def get_file_content(self, filepath):
        with open(filepath, 'rb') as fp:
            return fp.read()
    
    def recognize_book_cover(self, image_path):
        if not self.client:
            return self._mock_ocr_result(image_path)
        
        image = self.get_file_content(image_path)
        
        options = {}
        options["language_type"] = "CHN_ENG"
        options["detect_direction"] = "true"
        options["detect_language"] = "true"
        options["probability"] = "true"
        
        result = self.client.basicGeneral(image, options)
        
        return self._parse_ocr_result(result)
    
    def _parse_ocr_result(self, ocr_result):
        result = {
            'title': None,
            'subtitle': None,
            'author': None,
            'publisher': None,
            'isbn': None,
            'edition': None,
            'raw_text': '',
            'confidence': 0.0
        }
        
        if 'words_result' not in ocr_result:
            return result
        
        words_list = []
        for item in ocr_result.get('words_result', []):
            words = item.get('words', '')
            words_list.append(words)
        
        result['raw_text'] = '\n'.join(words_list)
        
        all_text = ' '.join(words_list)
        
        isbn_match = re.search(r'ISBN[:\s]?([\d\-Xx]+)', all_text)
        if isbn_match:
            result['isbn'] = isbn_match.group(1).replace('-', '').replace(' ', '')
        
        edition_patterns = [
            r'第(\d+)版',
            r'(\d+)[stndrh]{2}\s+[Ee]dition',
            r'[Ee]dition\s+(\d+)',
            r'(\d+)\s*版'
        ]
        for pattern in edition_patterns:
            edition_match = re.search(pattern, all_text)
            if edition_match:
                result['edition'] = f"第{edition_match.group(1)}版"
                break
        
        publisher_keywords = ['出版社', 'Press', 'Publisher', '出版']
        for word in words_list:
            for keyword in publisher_keywords:
                if keyword in word:
                    result['publisher'] = word
                    break
            if result['publisher']:
                break
        
        author_keywords = ['著', '编', '译', 'Author', '作者']
        for word in words_list:
            for keyword in author_keywords:
                if keyword in word and len(word) < 50:
                    result['author'] = word.replace(keyword, '').strip()
                    break
            if result['author']:
                break
        
        if words_list:
            potential_titles = [w for w in words_list if len(w) > 2 and len(w) < 100]
            if potential_titles:
                result['title'] = potential_titles[0]
                if len(potential_titles) > 1:
                    result['subtitle'] = potential_titles[1]
        
        if 'words_result_num' in ocr_result:
            result['confidence'] = min(0.95, ocr_result.get('words_result_num', 0) * 0.1)
        
        return result
    
    def _mock_ocr_result(self, image_path):
        mock_results = [
            {
                'title': '数据结构与算法分析',
                'subtitle': 'C语言描述',
                'author': 'Mark Allen Weiss',
                'publisher': '机械工业出版社',
                'isbn': '9787111127482',
                'edition': '第2版',
                'raw_text': '数据结构与算法分析\nC语言描述\nMark Allen Weiss著\n机械工业出版社\nISBN 978-7-111-12748-2\n第2版',
                'confidence': 0.92
            },
            {
                'title': '计算机网络',
                'subtitle': '自顶向下方法',
                'author': 'James F. Kurose',
                'publisher': '人民邮电出版社',
                'isbn': '9787115423826',
                'edition': '第7版',
                'raw_text': '计算机网络\n自顶向下方法\nJames F. Kurose著\n人民邮电出版社\nISBN 978-7-115-42382-6\n第7版',
                'confidence': 0.88
            }
        ]
        
        import random
        result = random.choice(mock_results)
        result['is_mock'] = True
        
        return result
    
    def enhance_result(self, ocr_result, additional_info=None):
        enhanced = ocr_result.copy()
        
        if additional_info:
            if 'title' in additional_info and not enhanced.get('title'):
                enhanced['title'] = additional_info['title']
            if 'isbn' in additional_info and not enhanced.get('isbn'):
                enhanced['isbn'] = additional_info['isbn']
        
        if enhanced.get('isbn') and len(enhanced['isbn']) >= 10:
            enhanced['isbn_valid'] = self._validate_isbn(enhanced['isbn'])
        
        return enhanced
    
    def _validate_isbn(self, isbn):
        isbn = isbn.replace('-', '').replace(' ', '').upper()
        
        if len(isbn) == 10:
            try:
                total = 0
                for i in range(9):
                    total += int(isbn[i]) * (10 - i)
                check = isbn[9]
                if check == 'X':
                    total += 10
                else:
                    total += int(check)
                return total % 11 == 0
            except:
                return False
        
        elif len(isbn) == 13:
            try:
                total = 0
                for i in range(12):
                    digit = int(isbn[i])
                    if i % 2 == 0:
                        total += digit
                    else:
                        total += digit * 3
                check_digit = (10 - (total % 10)) % 10
                return check_digit == int(isbn[12])
            except:
                return False
        
        return False
