from datetime import datetime
from app import db

class QuestionCategory(db.Model):
    __tablename__ = 'question_categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(256))
    parent_id = db.Column(db.Integer, db.ForeignKey('question_categories.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    questions = db.relationship('Question', backref='category', lazy='dynamic')
    children = db.relationship('QuestionCategory', backref=db.backref('parent', remote_side=[id]))

    def __repr__(self):
        return '<QuestionCategory %r>' % self.name

class QuestionType:
    SINGLE_CHOICE = 'single_choice'
    MULTIPLE_CHOICE = 'multiple_choice'
    TRUE_FALSE = 'true_false'
    FILL_BLANK = 'fill_blank'
    SHORT_ANSWER = 'short_answer'
    ESSAY = 'essay'
    
    CHOICES = [
        (SINGLE_CHOICE, '单选题'),
        (MULTIPLE_CHOICE, '多选题'),
        (TRUE_FALSE, '判断题'),
        (FILL_BLANK, '填空题'),
        (SHORT_ANSWER, '简答题'),
        (ESSAY, '论述题'),
    ]
    
    OBJECTIVE_TYPES = [SINGLE_CHOICE, MULTIPLE_CHOICE, TRUE_FALSE, FILL_BLANK]
    SUBJECTIVE_TYPES = [SHORT_ANSWER, ESSAY]

class Difficulty:
    EASY = 1
    MEDIUM = 2
    HARD = 3
    
    CHOICES = [
        (EASY, '容易'),
        (MEDIUM, '中等'),
        (HARD, '困难'),
    ]

class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('question_categories.id'))
    question_type = db.Column(db.String(32), nullable=False)
    difficulty = db.Column(db.Integer, default=Difficulty.MEDIUM)
    content = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON)
    correct_answer = db.Column(db.JSON)
    explanation = db.Column(db.Text)
    score = db.Column(db.Float, default=1.0)
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    correct_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    paper_questions = db.relationship('PaperQuestion', backref='question', lazy='dynamic')
    exam_answers = db.relationship('ExamAnswer', backref='question', lazy='dynamic')
    wrong_questions = db.relationship('WrongQuestion', backref='question', lazy='dynamic')

    def is_objective(self):
        return self.question_type in QuestionType.OBJECTIVE_TYPES

    def is_subjective(self):
        return self.question_type in QuestionType.SUBJECTIVE_TYPES

    def get_difficulty_name(self):
        for value, name in Difficulty.CHOICES:
            if value == self.difficulty:
                return name
        return '未知'

    def get_type_name(self):
        for value, name in QuestionType.CHOICES:
            if value == self.question_type:
                return name
        return '未知'

    def check_answer(self, user_answer):
        if self.is_subjective():
            return None
        
        if self.question_type == QuestionType.SINGLE_CHOICE:
            return user_answer == self.correct_answer
        elif self.question_type == QuestionType.MULTIPLE_CHOICE:
            if isinstance(user_answer, list):
                user_answer = set(user_answer)
            if isinstance(self.correct_answer, list):
                correct = set(self.correct_answer)
            else:
                correct = {self.correct_answer}
            return user_answer == correct
        elif self.question_type == QuestionType.TRUE_FALSE:
            return str(user_answer).lower() == str(self.correct_answer).lower()
        elif self.question_type == QuestionType.FILL_BLANK:
            if isinstance(self.correct_answer, list):
                return str(user_answer).strip() in [str(a).strip() for a in self.correct_answer]
            return str(user_answer).strip() == str(self.correct_answer).strip()
        
        return False

    def __repr__(self):
        return '<Question %r>' % self.id
