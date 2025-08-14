from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import current_user, login_required
from datetime import datetime
from app.models.task import Task
from app import db

tasks_bp = Blueprint('tasks', __name__, url_prefix='/tasks')

@tasks_bp.route('/dashboard')
@login_required
def dashboard():
    tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.due_date).all()
    return render_template('dashboard.html', tasks=tasks)

@tasks_bp.route('/create', methods=['POST'])
@login_required
def create_task():
    title = request.form.get('title')
    description = request.form.get('description')
    due_date_str = request.form.get('due_date')
    priority = int(request.form.get('priority', 1))
    
    due_date = None
    if due_date_str:
        due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
    
    task = Task(
        title=title,
        description=description,
        due_date=due_date,
        priority=priority,
        user_id=current_user.id
    )
    
    db.session.add(task)
    db.session.commit()
    
    flash('Task created successfully!')
    return redirect(url_for('tasks.dashboard'))

@tasks_bp.route('/update/<int:task_id>', methods=['POST'])
@login_required
def update_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Check if the task belongs to the current user
    if task.user_id != current_user.id:
        flash('You do not have permission to update this task')
        return redirect(url_for('tasks.dashboard'))
    
    task.title = request.form.get('title')
    task.description = request.form.get('description')
    due_date_str = request.form.get('due_date')
    task.priority = int(request.form.get('priority', 1))
    
    if due_date_str:
        task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
    
    task.completed = True if request.form.get('completed') else False
    
    db.session.commit()
    
    flash('Task updated successfully!')
    return redirect(url_for('tasks.dashboard'))

@tasks_bp.route('/delete/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Check if the task belongs to the current user
    if task.user_id != current_user.id:
        flash('You do not have permission to delete this task')
        return redirect(url_for('tasks.dashboard'))
    
    db.session.delete(task)
    db.session.commit()
    
    flash('Task deleted successfully!')
    return redirect(url_for('tasks.dashboard'))

# API endpoints for tasks
@tasks_bp.route('/api/tasks', methods=['GET'])
@login_required
def api_get_tasks():
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    return jsonify([task.to_dict() for task in tasks])

@tasks_bp.route('/api/tasks', methods=['POST'])
@login_required
def api_create_task():
    data = request.get_json()
    
    due_date = None
    if data.get('due_date'):
        due_date = datetime.fromisoformat(data.get('due_date'))
    
    task = Task(
        title=data.get('title'),
        description=data.get('description'),
        due_date=due_date,
        priority=data.get('priority', 1),
        user_id=current_user.id
    )
    
    db.session.add(task)
    db.session.commit()
    
    return jsonify(task.to_dict()), 201

@tasks_bp.route('/api/tasks/<int:task_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_task_operations(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Check if the task belongs to the current user
    if task.user_id != current_user.id:
        return jsonify({'error': 'You do not have permission to access this task'}), 403
    
    if request.method == 'GET':
        return jsonify(task.to_dict())
    
    elif request.method == 'PUT':
        data = request.get_json()
        
        task.title = data.get('title', task.title)
        task.description = data.get('description', task.description)
        
        if data.get('due_date'):
            task.due_date = datetime.fromisoformat(data.get('due_date'))
        
        task.priority = data.get('priority', task.priority)
        task.completed = data.get('completed', task.completed)
        
        db.session.commit()
        return jsonify(task.to_dict())
    
    elif request.method == 'DELETE':
        db.session.delete(task)
        db.session.commit()
        return jsonify({'message': 'Task deleted successfully'}), 200