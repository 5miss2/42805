from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, TextAreaField, SelectField, FloatField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, Optional, NumberRange
from app.models import QuestionCategory, QuestionType, Difficulty

class QuestionCategoryForm(FlaskForm):
    name = StringField('分类名称', validators=[DataRequired(), Length(1, 64)])
    description = TextAreaField('描述', validators=[Optional(), Length(max=256)])
    parent = SelectField('父分类', coerce=int, validators=[Optional()])
    submit = SubmitField('保存')

    def __init__(self, *args, **kwargs):
        super(QuestionCategoryForm, self).__init__(*args, **kwargs)
        self.parent.choices = [(0, '无（顶级分类）')] + \
            [(c.id, c.name) for c in QuestionCategory.query.filter_by(parent_id=None).all()]

class QuestionForm(FlaskForm):
    category = SelectField('题目分类', coerce=int, validators=[DataRequired()])
    question_type = SelectField('题目类型', validators=[DataRequired()])
    difficulty = SelectField('难度', coerce=int, validators=[DataRequired()])
    content = TextAreaField('题目内容', validators=[DataRequired()])
    options = TextAreaField('选项（JSON格式，多选题可选多个）', validators=[Optional()])
    correct_answer = TextAreaField('正确答案', validators=[DataRequired()])
    explanation = TextAreaField('答案解析', validators=[Optional()])
    score = FloatField('默认分值', validators=[DataRequired(), NumberRange(min=0)], default=1.0)
    is_active = BooleanField('启用', default=True)
    submit = SubmitField('保存')

    def __init__(self, *args, **kwargs):
        super(QuestionForm, self).__init__(*args, **kwargs)
        self.category.choices = [(c.id, c.name) for c in QuestionCategory.query.order_by(QuestionCategory.name).all()]
        self.question_type.choices = QuestionType.CHOICES
        self.difficulty.choices = Difficulty.CHOICES

class QuestionImportForm(FlaskForm):
    file = FileField('Excel文件', validators=[
        FileRequired(),
        FileAllowed(['xlsx', 'xls'], '只能上传Excel文件！')
    ])
    category = SelectField('默认分类', coerce=int, validators=[DataRequired()])
    submit = SubmitField('导入')

    def __init__(self, *args, **kwargs):
        super(QuestionImportForm, self).__init__(*args, **kwargs)
        self.category.choices = [(c.id, c.name) for c in QuestionCategory.query.order_by(QuestionCategory.name).all()]
