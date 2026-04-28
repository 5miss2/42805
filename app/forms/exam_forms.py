from datetime import datetime
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, IntegerField, FloatField, BooleanField, DateTimeField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, NumberRange
from app.models import Paper

class ExamForm(FlaskForm):
    title = StringField('考试名称', validators=[DataRequired(), Length(1, 256)])
    description = TextAreaField('考试描述', validators=[Optional()])
    paper = SelectField('选择试卷', coerce=int, validators=[DataRequired()])
    start_time = DateTimeField('开始时间', format='%Y-%m-%d %H:%M', validators=[DataRequired()])
    end_time = DateTimeField('结束时间', format='%Y-%m-%d %H:%M', validators=[DataRequired()])
    duration_minutes = IntegerField('考试时长（分钟）', validators=[DataRequired(), NumberRange(min=1)], default=90)
    max_attempts = IntegerField('允许考试次数', validators=[DataRequired(), NumberRange(min=1)], default=1)
    pass_score = FloatField('及格分数', validators=[DataRequired(), NumberRange(min=0)], default=60.0)
    show_score = BooleanField('考试结束后显示成绩', default=True)
    show_answer = BooleanField('考试结束后显示答案', default=False)
    allow_cheat_detection = BooleanField('启用防作弊检测', default=True)
    max_screen_switches = IntegerField('最大切屏次数', validators=[NumberRange(min=0)], default=3)
    ip_restriction = StringField('IP限制（可选，如: 192.168.1.）', validators=[Optional(), Length(max=256)])
    submit = SubmitField('保存')

    def __init__(self, *args, **kwargs):
        super(ExamForm, self).__init__(*args, **kwargs)
        from flask_login import current_user
        if current_user.is_administrator():
            papers = Paper.query.filter_by(status='published').order_by(Paper.created_at.desc()).all()
        else:
            papers = Paper.query.filter_by(
                status='published',
                creator_id=current_user.id
            ).order_by(Paper.created_at.desc()).all()
        self.paper.choices = [(p.id, p.title) for p in papers]
        
        if not self.start_time.data:
            self.start_time.data = datetime.now()

    def validate(self):
        if not super(ExamForm, self).validate():
            return False
        if self.start_time.data >= self.end_time.data:
            self.start_time.errors.append('开始时间必须早于结束时间')
            return False
        return True

class ExamAnswerForm(FlaskForm):
    submit = SubmitField('提交答案')
