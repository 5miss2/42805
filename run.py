import os
from app import create_app, db
from app.models import User, Role, Question, Paper, Exam, ExamRecord, WrongQuestion

app = create_app(os.getenv('FLASK_CONFIG') or 'default')

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db, 
        'User': User, 
        'Role': Role, 
        'Question': Question, 
        'Paper': Paper, 
        'Exam': Exam,
        'ExamRecord': ExamRecord,
        'WrongQuestion': WrongQuestion
    }

@app.cli.command()
def initdb():
    """Initialize the database."""
    db.create_all()
    Role.insert_roles()
    print('Database initialized.')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
