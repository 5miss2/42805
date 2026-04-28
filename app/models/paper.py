from datetime import datetime
from app import db

class PaperStatus:
    DRAFT = 'draft'
    PUBLISHED = 'published'
    ARCHIVED = 'archived'
    
    CHOICES = [
        (DRAFT, '草稿'),
        (PUBLISHED, '已发布'),
        (ARCHIVED, '已归档'),
    ]

class Paper(db.Model):
    __tablename__ = 'papers'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey('question_categories.id'))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    status = db.Column(db.String(32), default=PaperStatus.DRAFT)
    total_score = db.Column(db.Float, default=0.0)
    duration_minutes = db.Column(db.Integer, default=90)
    pass_score = db.Column(db.Float, default=60.0)
    shuffle_questions = db.Column(db.Boolean, default=False)
    shuffle_options = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    paper_questions = db.relationship('PaperQuestion', backref='paper', lazy='dynamic',
                                       order_by='PaperQuestion.order')
    exams = db.relationship('Exam', backref='paper', lazy='dynamic')

    def calculate_total_score(self):
        total = 0.0
        for pq in self.paper_questions:
            total += pq.score or 0.0
        self.total_score = total
        return total

    def get_questions(self):
        return [pq.question for pq in self.paper_questions.order_by(PaperQuestion.order).all()]

    def get_status_name(self):
        for value, name in PaperStatus.CHOICES:
            if value == self.status:
                return name
        return '未知'

    def __repr__(self):
        return '<Paper %r>' % self.title

class PaperQuestion(db.Model):
    __tablename__ = 'paper_questions'
    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('papers.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    order = db.Column(db.Integer, default=0)
    score = db.Column(db.Float, default=1.0)
    
    exam_answers = db.relationship('ExamAnswer', backref='paper_question', lazy='dynamic')

    def __repr__(self):
        return '<PaperQuestion paper_id=%d, question_id=%d>' % (self.paper_id, self.question_id)
