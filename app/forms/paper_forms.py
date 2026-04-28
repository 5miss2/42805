from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, IntegerField, FloatField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, NumberRange
from app.models import QuestionCategory, PaperStatus

class PaperForm(FlaskForm):
    title = StringField('试卷标题', validators=[DataRequired(), Length(1, 256)])
    description = TextAreaField('试卷描述', validators=[Optional()])
    category = SelectField('试卷分类', coerce=int, validators=[Optional()])
    duration_minutes = IntegerField('考试时长（分钟）', validators=[DataRequired(), NumberRange(min=1)], default=90)
    pass_score = FloatField('及格分数', validators=[DataRequired(), NumberRange(min=0)], default=60.0)
    shuffle_questions = BooleanField('题目随机排序', default=False)
    shuffle_options = BooleanField('选项随机排序', default=False)
    status = SelectField('状态', validators=[DataRequired()])
    submit = SubmitField('保存')

    def __init__(self, *args, **kwargs):
        super(PaperForm, self).__init__(*args, **kwargs)
        self.category.choices = [(0, '无分类')] + \
            [(c.id, c.name) for c in QuestionCategory.query.order_by(QuestionCategory.name).all()]
        self.status.choices = PaperStatus.CHOICES

class PaperQuestionForm(FlaskForm):
    question_id = SelectField('选择题目', coerce=int, validators=[DataRequired()])
    score = FloatField('题目分值', validators=[DataRequired(), NumberRange(min=0)], default=1.0)
    order = IntegerField('排序', validators=[DataRequired(), NumberRange(min=0)], default=0)
    submit = SubmitField('添加题目')

class SmartPaperForm(FlaskForm):
    category = SelectField('题目分类', coerce=int, validators=[DataRequired()])
    total_score = FloatField('总分', validators=[DataRequired(), NumberRange(min=0)], default=100.0)
    
    single_choice_count = IntegerField('单选题数量', validators=[NumberRange(min=0)], default=0)
    single_choice_score = FloatField('单选题每题分值', validators=[NumberRange(min=0)], default=2.0)
    single_choice_difficulty = SelectField('单选题难度', coerce=int, validators=[Optional()])
    
    multiple_choice_count = IntegerField('多选题数量', validators=[NumberRange(min=0)], default=0)
    multiple_choice_score = FloatField('多选题每题分值', validators=[NumberRange(min=0)], default=3.0)
    multiple_choice_difficulty = SelectField('多选题难度', coerce=int, validators=[Optional()])
    
    true_false_count = IntegerField('判断题数量', validators=[NumberRange(min=0)], default=0)
    true_false_score = FloatField('判断题每题分值', validators=[NumberRange(min=0)], default=1.0)
    true_false_difficulty = SelectField('判断题难度', coerce=int, validators=[Optional()])
    
    fill_blank_count = IntegerField('填空题数量', validators=[NumberRange(min=0)], default=0)
    fill_blank_score = FloatField('填空题每题分值', validators=[NumberRange(min=0)], default=2.0)
    fill_blank_difficulty = SelectField('填空题难度', coerce=int, validators=[Optional()])
    
    short_answer_count = IntegerField('简答题数量', validators=[NumberRange(min=0)], default=0)
    short_answer_score = FloatField('简答题每题分值', validators=[NumberRange(min=0)], default=5.0)
    short_answer_difficulty = SelectField('简答题难度', coerce=int, validators=[Optional()])
    
    essay_count = IntegerField('论述题数量', validators=[NumberRange(min=0)], default=0)
    essay_score = FloatField('论述题每题分值', validators=[NumberRange(min=0)], default=10.0)
    essay_difficulty = SelectField('论述题难度', coerce=int, validators=[Optional()])
    
    title = StringField('试卷标题', validators=[DataRequired(), Length(1, 256)])
    description = TextAreaField('试卷描述', validators=[Optional()])
    duration_minutes = IntegerField('考试时长（分钟）', validators=[DataRequired(), NumberRange(min=1)], default=90)
    pass_score = FloatField('及格分数', validators=[DataRequired(), NumberRange(min=0)], default=60.0)
    shuffle_questions = BooleanField('题目随机排序', default=False)
    shuffle_options = BooleanField('选项随机排序', default=False)
    
    submit = SubmitField('智能组卷')

    def __init__(self, *args, **kwargs):
        super(SmartPaperForm, self).__init__(*args, **kwargs)
        from app.models import QuestionCategory, Difficulty
        self.category.choices = [(c.id, c.name) for c in QuestionCategory.query.order_by(QuestionCategory.name).all()]
        
        difficulty_choices = [(0, '不限')] + Difficulty.CHOICES
        self.single_choice_difficulty.choices = difficulty_choices
        self.multiple_choice_difficulty.choices = difficulty_choices
        self.true_false_difficulty.choices = difficulty_choices
        self.fill_blank_difficulty.choices = difficulty_choices
        self.short_answer_difficulty.choices = difficulty_choices
        self.essay_difficulty.choices = difficulty_choices
