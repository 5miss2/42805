from datetime import datetime
from app import db

class ExamStatus:
    SCHEDULED = 'scheduled'
    IN_PROGRESS = 'in_progress'
    PENDING_REVIEW = 'pending_review'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    
    CHOICES = [
        (SCHEDULED, '已安排'),
        (IN_PROGRESS, '进行中'),
        (PENDING_REVIEW, '待批阅'),
        (COMPLETED, '已完成'),
        (CANCELLED, '已取消'),
    ]

class Exam(db.Model):
    __tablename__ = 'exams'
    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('papers.id'), nullable=False)
    title = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, default=90)
    status = db.Column(db.String(32), default=ExamStatus.SCHEDULED)
    max_attempts = db.Column(db.Integer, default=1)
    pass_score = db.Column(db.Float, default=60.0)
    show_score = db.Column(db.Boolean, default=True)
    show_answer = db.Column(db.Boolean, default=False)
    allow_cheat_detection = db.Column(db.Boolean, default=True)
    max_screen_switches = db.Column(db.Integer, default=3)
    ip_restriction = db.Column(db.String(256))
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    exam_records = db.relationship('ExamRecord', backref='exam', lazy='dynamic')

    def get_status_name(self):
        for value, name in ExamStatus.CHOICES:
            if value == self.status:
                return name
        return '未知'

    def is_available(self, student_id):
        if self.status != ExamStatus.IN_PROGRESS:
            return False
        now = datetime.utcnow()
        if now < self.start_time or now > self.end_time:
            return False
        record = ExamRecord.query.filter_by(exam_id=self.id, student_id=student_id).first()
        if record and record.status in [ExamRecordStatus.SUBMITTED, ExamRecordStatus.COMPLETED]:
            return False
        return True

    def get_average_score(self):
        records = ExamRecord.query.filter_by(
            exam_id=self.id,
            status=ExamRecordStatus.COMPLETED
        ).all()
        if not records:
            return 0.0
        total = sum(r.total_score or 0 for r in records)
        return round(total / len(records), 2)

    def get_pass_rate(self):
        records = ExamRecord.query.filter_by(
            exam_id=self.id,
            status=ExamRecordStatus.COMPLETED
        ).all()
        if not records:
            return 0.0
        passed = sum(1 for r in records if (r.total_score or 0) >= self.pass_score)
        return round(passed / len(records) * 100, 2)

    def __repr__(self):
        return '<Exam %r>' % self.title

class ExamRecordStatus:
    NOT_STARTED = 'not_started'
    IN_PROGRESS = 'in_progress'
    SUBMITTED = 'submitted'
    PENDING_REVIEW = 'pending_review'
    COMPLETED = 'completed'
    
    CHOICES = [
        (NOT_STARTED, '未开始'),
        (IN_PROGRESS, '进行中'),
        (SUBMITTED, '已提交'),
        (PENDING_REVIEW, '待批阅'),
        (COMPLETED, '已完成'),
    ]

class ExamRecord(db.Model):
    __tablename__ = 'exam_records'
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(32), default=ExamRecordStatus.NOT_STARTED)
    start_time = db.Column(db.DateTime)
    submit_time = db.Column(db.DateTime)
    time_spent_seconds = db.Column(db.Integer, default=0)
    total_score = db.Column(db.Float)
    objective_score = db.Column(db.Float, default=0.0)
    subjective_score = db.Column(db.Float, default=0.0)
    ip_address = db.Column(db.String(64))
    screen_switches = db.Column(db.Integer, default=0)
    cheat_flags = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    answers = db.relationship('ExamAnswer', backref='exam_record', lazy='dynamic')

    def get_status_name(self):
        for value, name in ExamRecordStatus.CHOICES:
            if value == self.status:
                return name
        return '未知'

    def calculate_objective_score(self):
        score = 0.0
        for answer in self.answers.filter_by(is_objective=True).all():
            if answer.is_correct:
                score += answer.score or 0
        self.objective_score = score
        return score

    def calculate_total_score(self):
        if self.status != ExamRecordStatus.COMPLETED:
            return None
        self.total_score = (self.objective_score or 0) + (self.subjective_score or 0)
        return self.total_score

    def is_passed(self, pass_score):
        if self.total_score is None:
            return False
        return self.total_score >= pass_score

    def add_cheat_flag(self, flag_type, message):
        import json
        try:
            flags = json.loads(self.cheat_flags or '[]')
        except (json.JSONDecodeError, ValueError, TypeError):
            flags = []
        flags.append({
            'type': flag_type,
            'message': message,
            'timestamp': datetime.utcnow().isoformat()
        })
        self.cheat_flags = json.dumps(flags, ensure_ascii=False)

    def __repr__(self):
        return '<ExamRecord exam_id=%d, student_id=%d>' % (self.exam_id, self.student_id)

class ExamAnswer(db.Model):
    __tablename__ = 'exam_answers'
    id = db.Column(db.Integer, primary_key=True)
    exam_record_id = db.Column(db.Integer, db.ForeignKey('exam_records.id'), nullable=False)
    paper_question_id = db.Column(db.Integer, db.ForeignKey('paper_questions.id'))
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    user_answer = db.Column(db.Text)
    correct_answer = db.Column(db.Text)
    score = db.Column(db.Float, default=0.0)
    is_objective = db.Column(db.Boolean, default=True)
    is_correct = db.Column(db.Boolean)
    teacher_comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return '<ExamAnswer exam_record_id=%d, question_id=%d>' % (self.exam_record_id, self.question_id)
