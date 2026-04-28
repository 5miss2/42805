import os
import sys
from datetime import datetime, timedelta

basedir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, basedir)

from app import create_app, db
from app.models import (
    User, Role, Permission,
    Question, QuestionCategory, QuestionType, Difficulty,
    Paper, PaperQuestion, PaperStatus,
    Exam, ExamStatus
)

def init_database():
    app = create_app('development')
    
    with app.app_context():
        db.create_all()
        
        print("=" * 50)
        print("正在初始化数据库...")
        print("=" * 50)
        
        print("\n[1/5] 创建角色...")
        Role.insert_roles()
        print("    角色创建完成: Student, Teacher, Administrator")
        
        print("\n[2/5] 创建管理员账户...")
        admin_role = Role.query.filter_by(name='Administrator').first()
        teacher_role = Role.query.filter_by(name='Teacher').first()
        student_role = Role.query.filter_by(name='Student').first()
        
        admin = User.query.filter_by(email='admin@example.com').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@example.com',
                real_name='系统管理员',
                student_id='ADMIN001',
                password='admin123',
                role=admin_role
            )
            db.session.add(admin)
            print("    管理员账户创建成功: admin / admin123")
        else:
            print("    管理员账户已存在")
        
        print("\n[3/5] 创建教师账户...")
        teacher = User.query.filter_by(email='teacher@example.com').first()
        if not teacher:
            teacher = User(
                username='teacher',
                email='teacher@example.com',
                real_name='张老师',
                student_id='TEA001',
                password='teacher123',
                role=teacher_role
            )
            db.session.add(teacher)
            print("    教师账户创建成功: teacher / teacher123")
        else:
            print("    教师账户已存在")
        
        print("\n[4/5] 创建学生账户...")
        student1 = User.query.filter_by(email='student1@example.com').first()
        if not student1:
            student1 = User(
                username='student1',
                email='student1@example.com',
                real_name='李小明',
                student_id='S2024001',
                password='student123',
                role=student_role
            )
            db.session.add(student1)
            print("    学生账户1创建成功: student1 / student123 (李小明)")
        else:
            print("    学生账户1已存在")
        
        student2 = User.query.filter_by(email='student2@example.com').first()
        if not student2:
            student2 = User(
                username='student2',
                email='student2@example.com',
                real_name='王小红',
                student_id='S2024002',
                password='student123',
                role=student_role
            )
            db.session.add(student2)
            print("    学生账户2创建成功: student2 / student123 (王小红)")
        else:
            print("    学生账户2已存在")
        
        print("\n[5/5] 创建示例数据（分类、题目、试卷、考试）...")
        
        category = QuestionCategory.query.filter_by(name='计算机科学').first()
        if not category:
            category = QuestionCategory(
                name='计算机科学',
                description='计算机科学与技术相关题目'
            )
            db.session.add(category)
            db.session.commit()
            print("    创建分类: 计算机科学")
        
        questions_data = [
            {
                'question_type': QuestionType.SINGLE_CHOICE,
                'difficulty': Difficulty.EASY,
                'content': 'Python中，以下哪个是正确的变量命名规则？',
                'options': ['变量名可以以数字开头', '变量名可以包含下划线', '变量名可以使用关键字', '变量名区分大小写'],
                'correct_answer': 'B',
                'explanation': 'Python变量名可以包含字母、数字和下划线，但不能以数字开头，不能使用关键字，且区分大小写。',
                'score': 2.0
            },
            {
                'question_type': QuestionType.SINGLE_CHOICE,
                'difficulty': Difficulty.EASY,
                'content': '以下哪个不是Python的数据类型？',
                'options': ['int', 'string', 'boolean', 'float'],
                'correct_answer': 'C',
                'explanation': 'Python中的布尔类型是bool，不是boolean。',
                'score': 2.0
            },
            {
                'question_type': QuestionType.MULTIPLE_CHOICE,
                'difficulty': Difficulty.MEDIUM,
                'content': '以下哪些是Python的内置数据结构？（多选）',
                'options': ['List', 'Tuple', 'Dictionary', 'Array'],
                'correct_answer': ['A', 'B', 'C'],
                'explanation': 'Python的内置数据结构包括List（列表）、Tuple（元组）、Dictionary（字典）和Set（集合）。Array不是Python的内置数据结构。',
                'score': 3.0
            },
            {
                'question_type': QuestionType.TRUE_FALSE,
                'difficulty': Difficulty.EASY,
                'content': 'Python是一种编译型编程语言。',
                'options': None,
                'correct_answer': 'false',
                'explanation': 'Python是一种解释型编程语言，不是编译型。',
                'score': 1.0
            },
            {
                'question_type': QuestionType.TRUE_FALSE,
                'difficulty': Difficulty.EASY,
                'content': '在Python中，列表（List）是可变的。',
                'options': None,
                'correct_answer': 'true',
                'explanation': 'Python中的列表是可变数据类型，可以修改其内容。',
                'score': 1.0
            },
            {
                'question_type': QuestionType.FILL_BLANK,
                'difficulty': Difficulty.EASY,
                'content': 'Python中用于定义函数的关键字是______。',
                'options': None,
                'correct_answer': 'def',
                'explanation': 'Python中使用def关键字来定义函数。',
                'score': 2.0
            },
            {
                'question_type': QuestionType.SHORT_ANSWER,
                'difficulty': Difficulty.MEDIUM,
                'content': '请简述Python中列表（List）和元组（Tuple）的区别。',
                'options': None,
                'correct_answer': '列表是可变的，可以修改、添加或删除元素，使用方括号[]定义；元组是不可变的，创建后不能修改，使用圆括号()定义。列表的访问速度较慢，元组的访问速度较快。',
                'explanation': '列表和元组都是Python中的序列类型，主要区别在于可变性。',
                'score': 5.0
            },
            {
                'question_type': QuestionType.SINGLE_CHOICE,
                'difficulty': Difficulty.MEDIUM,
                'content': '以下哪个方法可以向列表末尾添加元素？',
                'options': ['append()', 'insert()', 'extend()', 'add()'],
                'correct_answer': 'A',
                'explanation': 'append()方法用于向列表末尾添加单个元素；insert()用于在指定位置插入；extend()用于将另一个序列的元素添加到列表；add()是集合的方法。',
                'score': 2.0
            },
            {
                'question_type': QuestionType.SINGLE_CHOICE,
                'difficulty': Difficulty.HARD,
                'content': '以下关于Python装饰器的说法，错误的是？',
                'options': [
                    '装饰器可以修改函数的行为',
                    '装饰器本身也是一个函数',
                    '装饰器只能用于函数，不能用于类',
                    '装饰器使用@语法糖'
                ],
                'correct_answer': 'C',
                'explanation': 'Python装饰器既可以用于函数，也可以用于类。类装饰器可以修改类的行为。',
                'score': 3.0
            },
            {
                'question_type': QuestionType.MULTIPLE_CHOICE,
                'difficulty': Difficulty.HARD,
                'content': '以下哪些是Python的特点？（多选）',
                'options': ['面向对象', '解释执行', '强类型', '静态类型'],
                'correct_answer': ['A', 'B', 'C'],
                'explanation': 'Python是面向对象、解释执行、强类型的动态类型语言，不是静态类型。',
                'score': 4.0
            }
        ]
        
        for q_data in questions_data:
            existing = Question.query.filter_by(content=q_data['content']).first()
            if not existing:
                question = Question(
                    category_id=category.id,
                    question_type=q_data['question_type'],
                    difficulty=q_data['difficulty'],
                    content=q_data['content'],
                    options=q_data['options'],
                    correct_answer=q_data['correct_answer'],
                    explanation=q_data['explanation'],
                    score=q_data['score'],
                    creator_id=teacher.id,
                    is_active=True
                )
                db.session.add(question)
        
        db.session.commit()
        print("    创建了10道示例题目")
        
        paper = Paper.query.filter_by(title='Python基础测试试卷').first()
        if not paper:
            paper = Paper(
                title='Python基础测试试卷',
                description='这是一份Python基础知识测试试卷，包含单选题、多选题、判断题、填空题和简答题。',
                category_id=category.id,
                creator_id=teacher.id,
                status=PaperStatus.PUBLISHED,
                duration_minutes=60,
                pass_score=60.0,
                shuffle_questions=False,
                shuffle_options=False
            )
            db.session.add(paper)
            db.session.commit()
            
            questions = Question.query.filter_by(category_id=category.id).all()
            for i, q in enumerate(questions):
                pq = PaperQuestion(
                    paper_id=paper.id,
                    question_id=q.id,
                    order=i + 1,
                    score=q.score
                )
                db.session.add(pq)
            
            paper.calculate_total_score()
            db.session.commit()
            print("    创建试卷: Python基础测试试卷 (总分: %d分)" % paper.total_score)
        else:
            print("    试卷已存在")
        
        now = datetime.utcnow()
        exam = Exam.query.filter_by(title='Python基础知识考试').first()
        if not exam:
            exam = Exam(
                title='Python基础知识考试',
                description='本次考试为Python基础知识测试，旨在检验学生对Python基础语法和概念的掌握程度。',
                paper_id=paper.id,
                start_time=now - timedelta(hours=1),
                end_time=now + timedelta(days=7),
                duration_minutes=60,
                status=ExamStatus.IN_PROGRESS,
                max_attempts=1,
                pass_score=60.0,
                show_score=True,
                show_answer=True,
                allow_cheat_detection=True,
                max_screen_switches=3,
                creator_id=teacher.id
            )
            db.session.add(exam)
            db.session.commit()
            print("    创建考试: Python基础知识考试 (已开放)")
        else:
            print("    考试已存在")
        
        future_exam = Exam.query.filter_by(title='Python进阶考试').first()
        if not future_exam:
            future_exam = Exam(
                title='Python进阶考试',
                description='Python高级特性和进阶应用考试。',
                paper_id=paper.id,
                start_time=now + timedelta(days=3),
                end_time=now + timedelta(days=10),
                duration_minutes=90,
                status=ExamStatus.SCHEDULED,
                max_attempts=1,
                pass_score=70.0,
                show_score=True,
                show_answer=False,
                allow_cheat_detection=True,
                max_screen_switches=5,
                creator_id=teacher.id
            )
            db.session.add(future_exam)
            db.session.commit()
            print("    创建考试: Python进阶考试 (3天后开始)")
        else:
            print("    进阶考试已存在")
        
        db.session.commit()
        
        print("\n" + "=" * 50)
        print("数据库初始化完成！")
        print("=" * 50)
        print("\n测试账户信息：")
        print("-" * 40)
        print("管理员:")
        print("  用户名: admin")
        print("  密码: admin123")
        print("  邮箱: admin@example.com")
        print("\n教师:")
        print("  用户名: teacher")
        print("  密码: teacher123")
        print("  邮箱: teacher@example.com")
        print("\n学生:")
        print("  用户名: student1")
        print("  密码: student123")
        print("  姓名: 李小明")
        print("  学号: S2024001")
        print("\n  用户名: student2")
        print("  密码: student123")
        print("  姓名: 王小红")
        print("  学号: S2024002")
        print("-" * 40)
        print("\n系统访问地址: http://localhost:5000")
        print("\n" + "=" * 50)

if __name__ == '__main__':
    init_database()
