import requests
import json
from flask import current_app

class WeChatService:
    def __init__(self, app=None):
        self.app_id = None
        self.app_secret = None
        self.access_token = None
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        self.app_id = app.config.get('WECHAT_APP_ID', '')
        self.app_secret = app.config.get('WECHAT_APP_SECRET', '')
    
    def code2session(self, code):
        if not self.app_id or not self.app_secret:
            return self._mock_code2session(code)
        
        url = 'https://api.weixin.qq.com/sns/jscode2session'
        params = {
            'appid': self.app_id,
            'secret': self.app_secret,
            'js_code': code,
            'grant_type': 'authorization_code'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if 'errcode' in result and result['errcode'] != 0:
                return None, {'error': result.get('errmsg', '登录失败')}
            
            return result, None
        except Exception as e:
            return None, {'error': str(e)}
    
    def _mock_code2session(self, code):
        import random
        import string
        
        openid = 'o' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=27))
        session_key = ''.join(random.choices(string.ascii_letters + string.digits + '+/=', k=24))
        
        result = {
            'openid': openid,
            'session_key': session_key,
            'is_mock': True
        }
        
        return result, None
    
    def get_access_token(self):
        if not self.app_id or not self.app_secret:
            return None, {'error': '未配置微信小程序凭证'}
        
        url = 'https://api.weixin.qq.com/cgi-bin/token'
        params = {
            'grant_type': 'client_credential',
            'appid': self.app_id,
            'secret': self.app_secret
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if 'errcode' in result and result['errcode'] != 0:
                return None, {'error': result.get('errmsg', '获取access_token失败')}
            
            self.access_token = result.get('access_token')
            return self.access_token, None
        except Exception as e:
            return None, {'error': str(e)}
    
    def send_template_message(self, openid, template_id, page, data):
        access_token, error = self.get_access_token()
        if error:
            return None, error
        
        url = f'https://api.weixin.qq.com/cgi-bin/message/subscribe/send?access_token={access_token}'
        
        payload = {
            'touser': openid,
            'template_id': template_id,
            'page': page,
            'data': data
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            result = response.json()
            
            if 'errcode' in result and result['errcode'] != 0:
                return None, {'error': result.get('errmsg', '发送消息失败')}
            
            return result, None
        except Exception as e:
            return None, {'error': str(e)}
    
    def get_user_info(self, session_key, encrypted_data, iv):
        try:
            from Crypto.Cipher import AES
            from base64 import b64decode
            import json
            
            session_key = b64decode(session_key)
            encrypted_data = b64decode(encrypted_data)
            iv = b64decode(iv)
            
            cipher = AES.new(session_key, AES.MODE_CBC, iv)
            decrypted = cipher.decrypt(encrypted_data)
            
            pad = decrypted[-1]
            if isinstance(pad, int):
                decrypted = decrypted[:-pad]
            else:
                decrypted = decrypted[:-ord(pad)]
            
            user_info = json.loads(decrypted.decode('utf-8'))
            
            return user_info, None
        except Exception as e:
            return None, {'error': str(e)}
    
    def send_book_match_notification(self, openid, book_title, matched_count, locker_location=None):
        template_id = 'TEMPLATE_ID_BOOK_MATCH'
        
        data = {
            'thing1': {'value': book_title[:20]},
            'number2': {'value': str(matched_count)},
            'thing3': {'value': locker_location[:20] if locker_location else '系统自动匹配'}
        }
        
        return self.send_template_message(
            openid=openid,
            template_id=template_id,
            page='/pages/book/detail',
            data=data
        )
    
    def send_transaction_notification(self, openid, transaction_no, status, amount):
        template_id = 'TEMPLATE_ID_TRANSACTION'
        
        status_text = {
            'confirmed': '交易已确认',
            'pickup_ready': '待取件',
            'completed': '交易完成'
        }.get(status, status)
        
        data = {
            'character_string1': {'value': transaction_no},
            'phrase2': {'value': status_text[:10]},
            'amount3': {'value': f'¥{amount}'}
        }
        
        return self.send_template_message(
            openid=openid,
            template_id=template_id,
            page='/pages/transaction/detail',
            data=data
        )
