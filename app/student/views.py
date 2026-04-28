import json
from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import login_required, current_user
from app.student import student
from app.decorators import student_required
from app.models import (
    Exam, ExamStatus, ExamRecord, ExamRecordStatus, ExamAnswer,
    Paper, PaperQuestion, Question, QuestionType,
    WrongQuestion, WrongQuestionStatus, WrongQuestionReview
)
from app import db

@student.route('/dashboard')
@login_required
@student_required
def dashboard():
    now = datetime.utcnow()
    
    upcoming_exams = Exam.query.filter(
        Exam.status.in_([ExamStatus.SCHEDULED, ExamStatus.IN_PROGRESS]),
        Exam.start_time > now
    ).order_by(Exam.start_time).limit(5).all()
    
    in_progress_exams = Exam.query.filter(
        Exam.status == ExamStatus.IN_PROGRESS,
        Exam.start_time <= now,
        Exam.end_time >= now
    ).all()
    
    recent_records = ExamRecord.query.filter_by(
        student_id=current_user.id
    ).order_by(ExamRecord.created_at.desc()).limit(5).all()
    
    wrong_count = WrongQuestion.query.filter_by(
        student_id=current_user.id,
        status=WrongQuestionStatus.NEW
    ).count()
    
    return render_template('student/dashboard.html',
                         upcoming_exams=upcoming_exams,
                         in_progress_exams=in_progress_exams,
                         recent_records=recent_records,
                         wrong_count=wrong_count)

# ============ 考试功能 ============
@student.route('/exams')
@login_required
@student_required
def exams():
    now = datetime.utcnow()
    
    available_exams = Exam.query.filter(
        Exam.status == ExamStatus.IN_PROGRESS,
        Exam.start_time <= now,
        Exam.end_time >= now
    ).all()
    
    upcoming_exams = Exam.query.filter(
        Exam.status == ExamStatus.SCHEDULED,
        Exam.start_time > now
    ).order_by(Exam.start_time).all()
    
    completed_exams = Exam.query.join(ExamRecord).filter(
        ExamRecord.student_id == current_user.id,
        ExamRecord.status.in_([ExamRecordStatus.SUBMITTED, ExamRecordStatus.PENDING_REVIEW, ExamRecordStatus.COMPLETED])
    ).order_by(Exam.created_at.desc()).all()
    
    return render_template('student/exams.html',
                         available_exams=available_exams,
                         upcoming_exams=upcoming_exams,
                         completed_exams=completed_exams)

@student.route('/exam/<int:id>/start', methods=['GET', 'POST'])
@login_required
@student_required
def start_exam(id):
    exam = Exam.query.get_or_404(id)
    now = datetime.utcnow()
    
    if exam.status != ExamStatus.IN_PROGRESS:
        flash('该考试未开放。', 'danger')
        return redirect(url_for('student.exams'))
    
    if now < exam.start_time or now > exam.end_time:
        flash('不在考试时间范围内。', 'danger')
        return redirect(url_for('student.exams'))
    
    if exam.ip_restriction:
        client_ip = request.remote_addr
        if not client_ip.startswith(exam.ip_restriction):
            flash('您的IP地址不在允许的范围内。', 'danger')
            return redirect(url_for('student.exams'))
    
    in_progress_record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if in_progress_record:
        return redirect(url_for('student.take_exam', id=id))
    
    completed_attempts = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id
    ).filter(ExamRecord.status.in_([
        ExamRecordStatus.SUBMITTED,
        ExamRecordStatus.PENDING_REVIEW,
        ExamRecordStatus.COMPLETED
    ])).count()
    
    if completed_attempts >= exam.max_attempts:
        flash(f'您已达到最大尝试次数（{exam.max_attempts}次）。', 'danger')
        return redirect(url_for('student.exams'))
    
    record = ExamRecord(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS,
        start_time=now,
        ip_address=request.remote_addr,
        screen_switches=0
    )
    db.session.add(record)
    db.session.commit()
    
    _initialize_answers(record.id, exam.paper)
    
    return redirect(url_for('student.take_exam', id=id))

@student.route('/exam/<int:id>/take')
@login_required
@student_required
def take_exam(id):
    exam = Exam.query.get_or_404(id)
    record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if not record:
        flash('考试会话不存在或已结束。', 'danger')
        return redirect(url_for('student.exams'))
    
    now = datetime.utcnow()
    
    if exam.status != ExamStatus.IN_PROGRESS:
        _auto_submit_exam(record)
        flash('该考试已被取消或结束。', 'danger')
        return redirect(url_for('student.exams'))
    
    if now > exam.end_time:
        _auto_submit_exam(record)
        flash('考试已结束，已自动提交。', 'info')
        return redirect(url_for('student.exam_result', record_id=record.id))
    
    if exam.ip_restriction:
        client_ip = request.remote_addr
        if not client_ip.startswith(exam.ip_restriction):
            flash('您的IP地址不在允许的范围内。', 'danger')
            return redirect(url_for('student.exams'))
    
    elapsed_seconds = int((now - record.start_time).total_seconds())
    remaining_seconds = exam.duration_minutes * 60 - elapsed_seconds
    
    if remaining_seconds <= 0:
        _auto_submit_exam(record)
        flash('考试时间已到，已自动提交。', 'info')
        return redirect(url_for('student.exam_result', record_id=record.id))
    
    if exam.allow_cheat_detection and record.screen_switches >= exam.max_screen_switches:
        flash(f'切屏次数过多（{record.screen_switches}/{exam.max_screen_switches}），考试已结束。', 'danger')
        _auto_submit_exam(record)
        return redirect(url_for('student.exam_result', record_id=record.id))
    
    paper = exam.paper
    paper_questions = PaperQuestion.query.filter_by(
        paper_id=paper.id
    ).order_by(PaperQuestion.order).all()
    
    if paper.shuffle_questions:
        import random
        random.shuffle(paper_questions)
    
    questions_data = []
    for pq in paper_questions:
        answer = ExamAnswer.query.filter_by(
            exam_record_id=record.id,
            paper_question_id=pq.id
        ).first()
        
        question = pq.question
        options = None
        if question.options:
            if isinstance(question.options, str):
                try:
                    options = json.loads(question.options)
                except (json.JSONDecodeError, ValueError, TypeError):
                    options = question.options
            else:
                options = question.options
            
            if paper.shuffle_options and options and isinstance(options, list):
                import random
                if not isinstance(options[0], dict):
                    labeled_options = [{'label': chr(65 + i), 'text': opt} for i, opt in enumerate(options)]
                    random.shuffle(labeled_options)
                    options = labeled_options
                else:
                    random.shuffle(options)
        
        questions_data.append({
            'pq_id': pq.id,
            'question': question,
            'score': pq.score,
            'options': options,
            'user_answer': answer.user_answer if answer else None,
            'is_objective': question.is_objective()
        })
    
    return render_template('student/take_exam.html',
                         exam=exam,
                         record=record,
                         questions_data=questions_data,
                         remaining_seconds=remaining_seconds)

@student.route('/exam/<int:id>/save_answer', methods=['POST'])
@login_required
@student_required
def save_answer(id):
    exam = Exam.query.get_or_404(id)
    record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if not record:
        return jsonify({'success': False, 'error': '考试会话不存在'}), 400
    
    pq_id = request.form.get('pq_id', type=int)
    user_answer = request.form.get('answer', '')
    
    if not pq_id:
        return jsonify({'success': False, 'error': '缺少题目ID'}), 400
    
    answer = ExamAnswer.query.filter_by(
        exam_record_id=record.id,
        paper_question_id=pq_id
    ).first()
    
    if not answer:
        return jsonify({'success': False, 'error': '无效的题目ID'}), 400
    
    answer.user_answer = user_answer
    db.session.commit()
    
    return jsonify({'success': True})

@student.route('/exam/<int:id>/heartbeat', methods=['POST'])
@login_required
@student_required
def exam_heartbeat(id):
    record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if not record:
        return jsonify({'valid': False})
    
    now = datetime.utcnow()
    elapsed_seconds = int((now - record.start_time).total_seconds())
    exam = record.exam
    remaining_seconds = exam.duration_minutes * 60 - elapsed_seconds
    
    if remaining_seconds <= 0:
        _auto_submit_exam(record)
        return jsonify({'valid': False, 'reason': 'timeout'})
    
    return jsonify({
        'valid': True,
        'remaining_seconds': remaining_seconds,
        'screen_switches': record.screen_switches,
        'max_switches': exam.max_screen_switches
    })

@student.route('/exam/<int:id>/screen_switch', methods=['POST'])
@login_required
@student_required
def record_screen_switch(id):
    record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if not record:
        return jsonify({'success': False})
    
    exam = record.exam
    if not exam.allow_cheat_detection:
        return jsonify({'success': True})
    
    record.screen_switches = (record.screen_switches or 0) + 1
    record.add_cheat_flag('screen_switch', f'切屏次数: {record.screen_switches}')
    db.session.commit()
    
    if record.screen_switches >= exam.max_screen_switches:
        _auto_submit_exam(record)
        return jsonify({
            'success': True,
            'exceeded': True,
            'current': record.screen_switches,
            'max': exam.max_screen_switches
        })
    
    return jsonify({
        'success': True,
        'current': record.screen_switches,
        'max': exam.max_screen_switches
    })

@student.route('/exam/<int:id>/submit', methods=['POST'])
@login_required
@student_required
def submit_exam(id):
    exam = Exam.query.get_or_404(id)
    record = ExamRecord.query.filter_by(
        exam_id=id,
        student_id=current_user.id,
        status=ExamRecordStatus.IN_PROGRESS
    ).first()
    
    if not record:
        flash('考试会话不存在。', 'danger')
        return redirect(url_for('student.exams'))
    
    now = datetime.utcnow()
    record.submit_time = now
    record.time_spent_seconds = int((now - record.start_time).total_seconds())
    record.status = ExamRecordStatus.SUBMITTED
    
    _grade_objective_questions(record)
    
    has_subjective = ExamAnswer.query.filter_by(
        exam_record_id=record.id,
        is_objective=False
    ).first()
    
    if has_subjective:
        record.status = ExamRecordStatus.PENDING_REVIEW
    else:
        record.status = ExamRecordStatus.COMPLETED
        record.calculate_total_score()
    
    db.session.commit()
    
    _record_wrong_questions(record)
    
    flash('考试已成功提交！', 'success')
    return redirect(url_for('student.exam_result', record_id=record.id))

@student.route('/exam/result/<int:record_id>')
@login_required
@student_required
def exam_result(record_id):
    record = ExamRecord.query.get_or_404(record_id)
    
    if record.student_id != current_user.id:
        abort(403)
    
    exam = record.exam
    
    if not exam.show_score and record.status != ExamRecordStatus.COMPLETED:
        flash('成绩暂未公布。', 'info')
        return redirect(url_for('student.dashboard'))
    
    show_answer = exam.show_answer and record.status == ExamRecordStatus.COMPLETED
    
    answers = ExamAnswer.query.filter_by(
        exam_record_id=record_id
    ).order_by(ExamAnswer.id).all()
    
    is_passed = record.is_passed(exam.pass_score) if record.total_score is not None else None
    
    return render_template('student/exam_result.html',
                         record=record,
                         exam=exam,
                         answers=answers,
                         show_answer=show_answer,
                         is_passed=is_passed)

@student.route('/exam/history')
@login_required
@student_required
def exam_history():
    page = request.args.get('page', 1, type=int)
    pagination = ExamRecord.query.filter_by(
        student_id=current_user.id
    ).order_by(ExamRecord.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    records = pagination.items
    
    return render_template('student/exam_history.html',
                         records=records,
                         pagination=pagination)

# ============ 错题分析 ============
@student.route('/wrong_questions')
@login_required
@student_required
def wrong_questions():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    
    query = WrongQuestion.query.filter_by(student_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(WrongQuestion.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    wrong_questions = pagination.items
    
    stats = {
        'total': WrongQuestion.query.filter_by(student_id=current_user.id).count(),
        'new': WrongQuestion.query.filter_by(student_id=current_user.id, status=WrongQuestionStatus.NEW).count(),
        'reviewed': WrongQuestion.query.filter_by(student_id=current_user.id, status=WrongQuestionStatus.REVIEWED).count(),
        'mastered': WrongQuestion.query.filter_by(student_id=current_user.id, status=WrongQuestionStatus.MASTERED).count(),
    }
    
    return render_template('student/wrong_questions.html',
                         wrong_questions=wrong_questions,
                         pagination=pagination,
                         stats=stats,
                         current_status=status,
                         statuses=WrongQuestionStatus.CHOICES)

@student.route('/wrong_question/<int:id>/review', methods=['GET', 'POST'])
@login_required
@student_required
def review_wrong_question(id):
    wq = WrongQuestion.query.get_or_404(id)
    
    if wq.student_id != current_user.id:
        abort(403)
    
    if request.method == 'POST':
        user_answer = request.form.get('answer', '')
        is_correct = request.form.get('is_correct') == '1'
        notes = request.form.get('notes', '')
        
        if not is_correct:
            wq.error_count = (wq.error_count or 0) + 1
        
        wq.add_review(is_correct, notes)
        db.session.commit()
        
        flash('复习记录已保存。', 'success')
        return redirect(url_for('student.wrong_questions'))
    
    question = wq.question
    options = None
    if question.options:
        if isinstance(question.options, str):
            try:
                options = json.loads(question.options)
            except (json.JSONDecodeError, ValueError, TypeError):
                options = question.options
        else:
            options = question.options
    
    return render_template('student/review_wrong_question.html',
                         wq=wq,
                         question=question,
                         options=options)

@student.route('/wrong_question/<int:id>/practice')
@login_required
@student_required
def practice_wrong_question(id):
    wq = WrongQuestion.query.get_or_404(id)
    
    if wq.student_id != current_user.id:
        abort(403)
    
    question = wq.question
    options = None
    if question.options:
        if isinstance(question.options, str):
            try:
                options = json.loads(question.options)
            except (json.JSONDecodeError, ValueError, TypeError):
                options = question.options
        else:
            options = question.options
    
    return render_template('student/practice_wrong_question.html',
                         wq=wq,
                         question=question,
                         options=options)

# ============ 辅助函数 ============
def _initialize_answers(record_id, paper):
    paper_questions = PaperQuestion.query.filter_by(paper_id=paper.id).all()
    
    for pq in paper_questions:
        answer = ExamAnswer(
            exam_record_id=record_id,
            paper_question_id=pq.id,
            question_id=pq.question.id,
            score=0,
            is_objective=pq.question.is_objective(),
            correct_answer=json.dumps(pq.question.correct_answer, ensure_ascii=False) if pq.question.correct_answer else None
        )
        db.session.add(answer)
    
    db.session.commit()

def _parse_user_answer(user_answer, question_type):
    if not user_answer:
        return None
    
    user_answer = user_answer.strip()
    if not user_answer:
        return None
    
    if question_type == QuestionType.MULTIPLE_CHOICE:
        if user_answer.startswith('['):
            try:
                return json.loads(user_answer)
            except (json.JSONDecodeError, ValueError):
                pass
        
        if ',' in user_answer:
            return [item.strip() for item in user_answer.split(',')]
        
        return [user_answer]
    
    return user_answer

def _grade_objective_questions(record):
    answers = ExamAnswer.query.filter_by(
        exam_record_id=record.id,
        is_objective=True
    ).all()
    
    total_score = 0.0
    for answer in answers:
        pq = PaperQuestion.query.get(answer.paper_question_id)
        question = pq.question
        
        if not answer.user_answer:
            answer.is_correct = False
            answer.score = 0
            continue
        
        parsed_answer = _parse_user_answer(answer.user_answer, question.question_type)
        
        if parsed_answer is None:
            answer.is_correct = False
            answer.score = 0
            continue
        
        is_correct = question.check_answer(parsed_answer)
        
        answer.is_correct = is_correct
        if is_correct:
            answer.score = pq.score
            total_score += pq.score
        else:
            answer.score = 0
    
    record.objective_score = total_score
    db.session.commit()

def _record_wrong_questions(record):
    answers = ExamAnswer.query.filter_by(
        exam_record_id=record.id,
        is_objective=True,
        is_correct=False
    ).all()
    
    for answer in answers:
        existing = WrongQuestion.query.filter_by(
            student_id=record.student_id,
            question_id=answer.question_id
        ).first()
        
        if existing:
            existing.error_count = (existing.error_count or 0) + 1
            existing.user_answer = answer.user_answer
            existing.status = WrongQuestionStatus.NEW
        else:
            wq = WrongQuestion(
                student_id=record.student_id,
                question_id=answer.question_id,
                exam_record_id=record.id,
                user_answer=answer.user_answer,
                correct_answer=answer.correct_answer,
                error_count=1,
                review_count=0,
                status=WrongQuestionStatus.NEW
            )
            db.session.add(wq)
    
    db.session.commit()

def _auto_submit_exam(record):
    now = datetime.utcnow()
    record.submit_time = now
    record.time_spent_seconds = int((now - record.start_time).total_seconds())
    record.status = ExamRecordStatus.SUBMITTED
    
    _grade_objective_questions(record)
    
    has_subjective = ExamAnswer.query.filter_by(
        exam_record_id=record.id,
        is_objective=False
    ).first()
    
    if has_subjective:
        record.status = ExamRecordStatus.PENDING_REVIEW
    else:
        record.status = ExamRecordStatus.COMPLETED
        record.calculate_total_score()
    
    db.session.commit()
    _record_wrong_questions(record)
