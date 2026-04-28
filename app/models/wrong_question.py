from datetime import datetime
from app import db

class WrongQuestionStatus:
    NEW = 'new'
    REVIEWED = 'reviewed'
    MASTERED = 'mastered'
    
    CHOICES = [
        (NEW, '新增'),
        (REVIEWED, '已复习'),
        (MASTERED, '已掌握'),
    ]

class WrongQuestion(db.Model):
    __tablename__ = 'wrong_questions'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    exam_record_id = db.Column(db.Integer, db.ForeignKey('exam_records.id'))
    user_answer = db.Column(db.Text)
    correct_answer = db.Column(db.Text)
    error_count = db.Column(db.Integer, default=1)
    review_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(32), default=WrongQuestionStatus.NEW)
    last_review_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    reviews = db.relationship('WrongQuestionReview', backref='wrong_question', lazy='dynamic',
                               order_by='WrongQuestionReview.created_at.desc()')

    def get_status_name(self):
        for value, name in WrongQuestionStatus.CHOICES:
            if value == self.status:
                return name
        return '未知'

    def add_review(self, is_correct, notes=''):
        self.review_count += 1
        self.last_review_at = datetime.utcnow()
        if is_correct:
            if self.review_count >= 3:
                self.status = WrongQuestionStatus.MASTERED
            else:
                self.status = WrongQuestionStatus.REVIEWED
        review = WrongQuestionReview(
            wrong_question_id=self.id,
            is_correct=is_correct,
            notes=notes
        )
        db.session.add(review)
        return review

    def __repr__(self):
        return '<WrongQuestion student_id=%d, question_id=%d>' % (self.student_id, self.question_id)

class WrongQuestionReview(db.Model):
    __tablename__ = 'wrong_question_reviews'
    id = db.Column(db.Integer, primary_key=True)
    wrong_question_id = db.Column(db.Integer, db.ForeignKey('wrong_questions.id'), nullable=False)
    is_correct = db.Column(db.Boolean, nullable=False)
    user_answer = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return '<WrongQuestionReview id=%d, is_correct=%s>' % (self.id, self.is_correct)
