import os
from app import create_app, db
from app.models import User, Book, Course, Transaction, Locker

app = create_app(os.environ.get('FLASK_ENV') or 'default')

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Book': Book,
        'Course': Course,
        'Transaction': Transaction,
        'Locker': Locker
    }

@app.cli.command()
def initdb():
    db.create_all()
    print('数据库初始化完成')

@app.cli.command()
def seeddb():
    from app.models import Major, Grade
    
    majors = [
        {'name': '计算机科学与技术', 'code': 'CS'},
        {'name': '软件工程', 'code': 'SE'},
        {'name': '电子信息工程', 'code': 'EE'},
        {'name': '机械工程', 'code': 'ME'},
        {'name': '土木工程', 'code': 'CE'}
    ]
    
    for m in majors:
        major = Major.query.filter_by(code=m['code']).first()
        if not major:
            major = Major(name=m['name'], code=m['code'])
            db.session.add(major)
    
    grades = [
        {'year': 2020, 'name': '2020级'},
        {'year': 2021, 'name': '2021级'},
        {'year': 2022, 'name': '2022级'},
        {'year': 2023, 'name': '2023级'},
        {'year': 2024, 'name': '2024级'}
    ]
    
    for g in grades:
        grade = Grade.query.filter_by(year=g['year']).first()
        if not grade:
            grade = Grade(year=g['year'], name=g['name'])
            db.session.add(grade)
    
    db.session.commit()
    print('数据库种子数据已添加')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
