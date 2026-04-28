import json
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.teacher import teacher
from app.decorators import teacher_required
from app.forms import (
    QuestionForm, QuestionCategoryForm,
    PaperForm, SmartPaperForm, ExamForm
)
from app.models import (
    Question, QuestionCategory, QuestionType, Difficulty,
    Paper, PaperQuestion, PaperStatus,
    Exam, ExamStatus, ExamRecord, ExamRecordStatus, ExamAnswer
)
from app import db

@teacher.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    question_count = Question.query.filter_by(
        creator_id=current_user.id
    ).count() if not current_user.is_administrator() else Question.query.count()
    
    paper_count = Paper.query.filter_by(
        creator_id=current_user.id
    ).count() if not current_user.is_administrator() else Paper.query.count()
    
    exam_count = Exam.query.filter_by(
        creator_id=current_user.id
    ).count() if not current_user.is_administrator() else Exam.query.count()
    
    recent_exams = Exam.query.filter_by(
        creator_id=current_user.id
    ).order_by(Exam.created_at.desc()).limit(5).all() if not current_user.is_administrator() \
        else Exam.query.order_by(Exam.created_at.desc()).limit(5).all()
    
    return render_template('teacher/dashboard.html',
                         question_count=question_count,
                         paper_count=paper_count,
                         exam_count=exam_count,
                         recent_exams=recent_exams)

# ============ 题库管理 ============
@teacher.route('/questions')
@login_required
@teacher_required
def questions():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', 0, type=int)
    question_type = request.args.get('type', '')
    difficulty = request.args.get('difficulty', 0, type=int)
    
    query = Question.query
    if not current_user.is_administrator():
        query = query.filter_by(creator_id=current_user.id)
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    if question_type:
        query = query.filter_by(question_type=question_type)
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    
    pagination = query.order_by(Question.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    questions = pagination.items
    
    categories = QuestionCategory.query.order_by(QuestionCategory.name).all()
    
    return render_template('teacher/questions.html',
                         questions=questions,
                         pagination=pagination,
                         categories=categories,
                         question_types=QuestionType.CHOICES,
                         difficulties=Difficulty.CHOICES,
                         current_category=category_id,
                         current_type=question_type,
                         current_difficulty=difficulty)

@teacher.route('/question/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_question():
    form = QuestionForm()
    if form.validate_on_submit():
        question = Question(
            category_id=form.category.data,
            question_type=form.question_type.data,
            difficulty=form.difficulty.data,
            content=form.content.data,
            options=_parse_json_field(form.options.data),
            correct_answer=_parse_json_field(form.correct_answer.data),
            explanation=form.explanation.data,
            score=form.score.data,
            is_active=form.is_active.data,
            creator_id=current_user.id
        )
        db.session.add(question)
        db.session.commit()
        flash('题目已添加。', 'success')
        return redirect(url_for('teacher.questions'))
    
    return render_template('teacher/question_form.html', form=form, title='添加题目')

@teacher.route('/question/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_question(id):
    question = Question.query.get_or_404(id)
    if not current_user.is_administrator() and question.creator_id != current_user.id:
        flash('您没有权限编辑此题目。', 'danger')
        return redirect(url_for('teacher.questions'))
    
    form = QuestionForm(obj=question)
    if form.validate_on_submit():
        question.category_id = form.category.data
        question.question_type = form.question_type.data
        question.difficulty = form.difficulty.data
        question.content = form.content.data
        question.options = _parse_json_field(form.options.data)
        question.correct_answer = _parse_json_field(form.correct_answer.data)
        question.explanation = form.explanation.data
        question.score = form.score.data
        question.is_active = form.is_active.data
        db.session.commit()
        flash('题目已更新。', 'success')
        return redirect(url_for('teacher.questions'))
    
    form.category.data = question.category_id
    if question.options:
        form.options.data = json.dumps(question.options, ensure_ascii=False)
    if question.correct_answer:
        form.correct_answer.data = json.dumps(question.correct_answer, ensure_ascii=False)
    
    return render_template('teacher/question_form.html', form=form, title='编辑题目')

@teacher.route('/question/<int:id>/delete', methods=['POST'])
@login_required
@teacher_required
def delete_question(id):
    question = Question.query.get_or_404(id)
    if not current_user.is_administrator() and question.creator_id != current_user.id:
        flash('您没有权限删除此题目。', 'danger')
        return redirect(url_for('teacher.questions'))
    
    paper_question_count = question.paper_questions.count()
    if paper_question_count > 0:
        flash(f'该题目已被 {paper_question_count} 份试卷引用，无法删除。', 'danger')
        return redirect(url_for('teacher.view_question', id=id))
    
    db.session.delete(question)
    db.session.commit()
    flash('题目已删除。', 'success')
    return redirect(url_for('teacher.questions'))

@teacher.route('/question/<int:id>')
@login_required
@teacher_required
def view_question(id):
    question = Question.query.get_or_404(id)
    return render_template('teacher/question_detail.html', question=question)

# ============ 题目分类管理 ============
@teacher.route('/categories')
@login_required
@teacher_required
def categories():
    categories = QuestionCategory.query.filter_by(parent_id=None).order_by(
        QuestionCategory.name
    ).all()
    return render_template('teacher/categories.html', categories=categories)

@teacher.route('/category/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_category():
    form = QuestionCategoryForm()
    if form.validate_on_submit():
        category = QuestionCategory(
            name=form.name.data,
            description=form.description.data,
            parent_id=form.parent.data if form.parent.data else None
        )
        db.session.add(category)
        db.session.commit()
        flash('分类已添加。', 'success')
        return redirect(url_for('teacher.categories'))
    return render_template('teacher/category_form.html', form=form, title='添加分类')

@teacher.route('/category/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_category(id):
    category = QuestionCategory.query.get_or_404(id)
    form = QuestionCategoryForm(obj=category)
    if form.validate_on_submit():
        category.name = form.name.data
        category.description = form.description.data
        category.parent_id = form.parent.data if form.parent.data else None
        db.session.commit()
        flash('分类已更新。', 'success')
        return redirect(url_for('teacher.categories'))
    form.parent.data = category.parent_id or 0
    return render_template('teacher/category_form.html', form=form, title='编辑分类')

# ============ 试卷管理 ============
@teacher.route('/papers')
@login_required
@teacher_required
def papers():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    
    query = Paper.query
    if not current_user.is_administrator():
        query = query.filter_by(creator_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(Paper.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    papers = pagination.items
    
    return render_template('teacher/papers.html',
                         papers=papers,
                         pagination=pagination,
                         statuses=PaperStatus.CHOICES,
                         current_status=status)

@teacher.route('/paper/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_paper():
    form = PaperForm()
    if form.validate_on_submit():
        paper = Paper(
            title=form.title.data,
            description=form.description.data,
            category_id=form.category.data if form.category.data else None,
            duration_minutes=form.duration_minutes.data,
            pass_score=form.pass_score.data,
            shuffle_questions=form.shuffle_questions.data,
            shuffle_options=form.shuffle_options.data,
            status=form.status.data,
            creator_id=current_user.id
        )
        db.session.add(paper)
        db.session.commit()
        flash('试卷已创建。', 'success')
        return redirect(url_for('teacher.edit_paper_questions', id=paper.id))
    return render_template('teacher/paper_form.html', form=form, title='创建试卷')

@teacher.route('/paper/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_paper(id):
    paper = Paper.query.get_or_404(id)
    if not current_user.is_administrator() and paper.creator_id != current_user.id:
        flash('您没有权限编辑此试卷。', 'danger')
        return redirect(url_for('teacher.papers'))
    
    form = PaperForm(obj=paper)
    if form.validate_on_submit():
        paper.title = form.title.data
        paper.description = form.description.data
        paper.category_id = form.category.data if form.category.data else None
        paper.duration_minutes = form.duration_minutes.data
        paper.pass_score = form.pass_score.data
        paper.shuffle_questions = form.shuffle_questions.data
        paper.shuffle_options = form.shuffle_options.data
        paper.status = form.status.data
        db.session.commit()
        flash('试卷已更新。', 'success')
        return redirect(url_for('teacher.papers'))
    
    form.category.data = paper.category_id or 0
    return render_template('teacher/paper_form.html', form=form, title='编辑试卷')

@teacher.route('/paper/<int:id>/questions')
@login_required
@teacher_required
def edit_paper_questions(id):
    paper = Paper.query.get_or_404(id)
    if not current_user.is_administrator() and paper.creator_id != current_user.id:
        flash('您没有权限编辑此试卷。', 'danger')
        return redirect(url_for('teacher.papers'))
    
    paper_questions = PaperQuestion.query.filter_by(
        paper_id=paper.id
    ).order_by(PaperQuestion.order).all()
    
    available_questions = Question.query.filter_by(is_active=True)
    if not current_user.is_administrator():
        available_questions = available_questions.filter_by(creator_id=current_user.id)
    available_questions = available_questions.order_by(Question.created_at.desc()).limit(100).all()
    
    return render_template('teacher/paper_questions.html',
                         paper=paper,
                         paper_questions=paper_questions,
                         available_questions=available_questions)

@teacher.route('/paper/<int:paper_id>/add_question', methods=['POST'])
@login_required
@teacher_required
def add_question_to_paper(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    question_id = request.form.get('question_id', type=int)
    score = request.form.get('score', 1.0, type=float)
    
    if not question_id:
        flash('请选择题目。', 'danger')
        return redirect(url_for('teacher.edit_paper_questions', id=paper_id))
    
    existing = PaperQuestion.query.filter_by(paper_id=paper_id, question_id=question_id).first()
    if existing:
        flash('该题目已在试卷中。', 'warning')
        return redirect(url_for('teacher.edit_paper_questions', id=paper_id))
    
    max_order = db.session.query(db.func.max(PaperQuestion.order)).filter_by(
        paper_id=paper_id
    ).scalar() or 0
    
    pq = PaperQuestion(
        paper_id=paper_id,
        question_id=question_id,
        score=score,
        order=max_order + 1
    )
    db.session.add(pq)
    db.session.commit()
    
    paper.calculate_total_score()
    db.session.commit()
    
    flash('题目已添加到试卷。', 'success')
    return redirect(url_for('teacher.edit_paper_questions', id=paper_id))

@teacher.route('/paper/<int:paper_id>/remove_question/<int:pq_id>', methods=['POST'])
@login_required
@teacher_required
def remove_question_from_paper(paper_id, pq_id):
    pq = PaperQuestion.query.get_or_404(pq_id)
    if pq.paper_id != paper_id:
        flash('无效的操作。', 'danger')
        return redirect(url_for('teacher.edit_paper_questions', id=paper_id))
    
    db.session.delete(pq)
    db.session.commit()
    
    paper = Paper.query.get(paper_id)
    paper.calculate_total_score()
    db.session.commit()
    
    flash('题目已从试卷中移除。', 'success')
    return redirect(url_for('teacher.edit_paper_questions', id=paper_id))

@teacher.route('/paper/<int:paper_id>/smart_add', methods=['POST'])
@login_required
@teacher_required
def smart_add_questions(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    form = SmartPaperForm()
    
    if form.validate_on_submit():
        total_added = 0
        order = PaperQuestion.query.filter_by(paper_id=paper_id).count()
        
        type_configs = [
            ('single_choice', QuestionType.SINGLE_CHOICE),
            ('multiple_choice', QuestionType.MULTIPLE_CHOICE),
            ('true_false', QuestionType.TRUE_FALSE),
            ('fill_blank', QuestionType.FILL_BLANK),
            ('short_answer', QuestionType.SHORT_ANSWER),
            ('essay', QuestionType.ESSAY),
        ]
        
        for prefix, q_type in type_configs:
            count = getattr(form, f'{prefix}_count').data or 0
            if count <= 0:
                continue
            
            score = getattr(form, f'{prefix}_score').data or 1.0
            difficulty = getattr(form, f'{prefix}_difficulty').data
            
            query = Question.query.filter_by(
                question_type=q_type,
                is_active=True
            )
            if form.category.data:
                query = query.filter_by(category_id=form.category.data)
            if difficulty:
                query = query.filter_by(difficulty=difficulty)
            if not current_user.is_administrator():
                query = query.filter_by(creator_id=current_user.id)
            
            questions = query.order_by(db.func.random()).limit(count).all()
            
            for q in questions:
                existing = PaperQuestion.query.filter_by(
                    paper_id=paper_id,
                    question_id=q.id
                ).first()
                if not existing:
                    order += 1
                    pq = PaperQuestion(
                        paper_id=paper_id,
                        question_id=q.id,
                        score=score,
                        order=order
                    )
                    db.session.add(pq)
                    total_added += 1
        
        db.session.commit()
        paper.calculate_total_score()
        db.session.commit()
        
        flash(f'已智能添加 {total_added} 道题目。', 'success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{getattr(form, field).label.text}: {error}', 'danger')
    
    return redirect(url_for('teacher.edit_paper_questions', id=paper_id))

# ============ 考试管理 ============
@teacher.route('/exams')
@login_required
@teacher_required
def exams():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    
    query = Exam.query
    if not current_user.is_administrator():
        query = query.filter_by(creator_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(Exam.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    exams = pagination.items
    
    return render_template('teacher/exams.html',
                         exams=exams,
                         pagination=pagination,
                         statuses=ExamStatus.CHOICES,
                         current_status=status)

@teacher.route('/exam/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_exam():
    form = ExamForm()
    if form.validate_on_submit():
        exam = Exam(
            title=form.title.data,
            description=form.description.data,
            paper_id=form.paper.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            duration_minutes=form.duration_minutes.data,
            max_attempts=form.max_attempts.data,
            pass_score=form.pass_score.data,
            show_score=form.show_score.data,
            show_answer=form.show_answer.data,
            allow_cheat_detection=form.allow_cheat_detection.data,
            max_screen_switches=form.max_screen_switches.data,
            ip_restriction=form.ip_restriction.data,
            creator_id=current_user.id
        )
        db.session.add(exam)
        db.session.commit()
        flash('考试已创建。', 'success')
        return redirect(url_for('teacher.exams'))
    return render_template('teacher/exam_form.html', form=form, title='创建考试')

@teacher.route('/exam/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_exam(id):
    exam = Exam.query.get_or_404(id)
    if not current_user.is_administrator() and exam.creator_id != current_user.id:
        flash('您没有权限编辑此考试。', 'danger')
        return redirect(url_for('teacher.exams'))
    
    form = ExamForm(obj=exam)
    if form.validate_on_submit():
        exam.title = form.title.data
        exam.description = form.description.data
        exam.paper_id = form.paper.data
        exam.start_time = form.start_time.data
        exam.end_time = form.end_time.data
        exam.duration_minutes = form.duration_minutes.data
        exam.max_attempts = form.max_attempts.data
        exam.pass_score = form.pass_score.data
        exam.show_score = form.show_score.data
        exam.show_answer = form.show_answer.data
        exam.allow_cheat_detection = form.allow_cheat_detection.data
        exam.max_screen_switches = form.max_screen_switches.data
        exam.ip_restriction = form.ip_restriction.data
        db.session.commit()
        flash('考试已更新。', 'success')
        return redirect(url_for('teacher.exams'))
    
    form.paper.data = exam.paper_id
    return render_template('teacher/exam_form.html', form=form, title='编辑考试')

@teacher.route('/exam/<int:id>/records')
@login_required
@teacher_required
def exam_records(id):
    exam = Exam.query.get_or_404(id)
    if not current_user.is_administrator() and exam.creator_id != current_user.id:
        flash('您没有权限查看此考试记录。', 'danger')
        return redirect(url_for('teacher.exams'))
    
    page = request.args.get('page', 1, type=int)
    pagination = ExamRecord.query.filter_by(exam_id=id).order_by(
        ExamRecord.total_score.desc().nullslast(),
        ExamRecord.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    records = pagination.items
    
    stats = {
        'total': ExamRecord.query.filter_by(exam_id=id).count(),
        'completed': ExamRecord.query.filter_by(
            exam_id=id, status=ExamRecordStatus.COMPLETED
        ).count(),
        'avg_score': exam.get_average_score(),
        'pass_rate': exam.get_pass_rate(),
    }
    
    return render_template('teacher/exam_records.html',
                         exam=exam,
                         records=records,
                         pagination=pagination,
                         stats=stats)

@teacher.route('/exam_record/<int:id>/review')
@login_required
@teacher_required
def review_exam_record(id):
    record = ExamRecord.query.get_or_404(id)
    exam = record.exam
    
    if not current_user.is_administrator() and exam.creator_id != current_user.id:
        flash('您没有权限批阅此试卷。', 'danger')
        return redirect(url_for('teacher.exams'))
    
    answers = ExamAnswer.query.filter_by(exam_record_id=id).order_by(
        ExamAnswer.id
    ).all()
    
    return render_template('teacher/review_exam.html',
                         record=record,
                         exam=exam,
                         answers=answers)

@teacher.route('/exam_record/<int:id>/save_score', methods=['POST'])
@login_required
@teacher_required
def save_subjective_scores(id):
    record = ExamRecord.query.get_or_404(id)
    exam = record.exam
    
    if not current_user.is_administrator() and exam.creator_id != current_user.id:
        flash('您没有权限批阅此试卷。', 'danger')
        return redirect(url_for('teacher.exams'))
    
    subjective_score = 0.0
    for key, value in request.form.items():
        if key.startswith('score_'):
            answer_id = int(key.split('_')[1])
            score = float(value) if value else 0
            answer = ExamAnswer.query.get(answer_id)
            if answer and answer.exam_record_id == id and not answer.is_objective:
                answer.score = score
                answer.is_correct = (score > 0)
                subjective_score += score
    
    record.subjective_score = subjective_score
    record.status = ExamRecordStatus.COMPLETED
    record.calculate_total_score()
    db.session.commit()
    
    flash('主观题评分已保存。', 'success')
    return redirect(url_for('teacher.review_exam_record', id=id))

# ============ 成绩统计 ============
@teacher.route('/statistics')
@login_required
@teacher_required
def statistics():
    exams = Exam.query.filter_by(
        creator_id=current_user.id
    ).order_by(Exam.created_at.desc()).limit(10).all() if not current_user.is_administrator() \
        else Exam.query.order_by(Exam.created_at.desc()).limit(10).all()
    
    exam_stats = []
    for exam in exams:
        stats = {
            'exam': exam,
            'total_records': ExamRecord.query.filter_by(exam_id=exam.id).count(),
            'completed_records': ExamRecord.query.filter_by(
                exam_id=exam.id, status=ExamRecordStatus.COMPLETED
            ).count(),
            'avg_score': exam.get_average_score(),
            'pass_rate': exam.get_pass_rate(),
        }
        exam_stats.append(stats)
    
    return render_template('teacher/statistics.html', exam_stats=exam_stats)

def _parse_json_field(value):
    if not value:
        return None
    value = value.strip()
    if not value:
        return None
    
    if value.startswith('[') or value.startswith('{'):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
    
    if '|' in value:
        return [item.strip() for item in value.split('|')]
    
    return value
