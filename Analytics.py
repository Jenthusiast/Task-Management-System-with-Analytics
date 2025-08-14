from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from app.models.task import Task
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime, timedelta
import os

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')

@analytics_bp.route('/')
@login_required
def analytics_dashboard():
    # Generate analytics data
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    
    # Task completion rate
    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task.completed)
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # Tasks by priority
    priority_counts = {
        'Low': sum(1 for task in tasks if task.priority == 1),
        'Medium': sum(1 for task in tasks if task.priority == 2),
        'High': sum(1 for task in tasks if task.priority == 3)
    }
    
    # Tasks by due date (this week, next week, future)
    today = datetime.utcnow().date()
    this_week_end = today + timedelta(days=(6 - today.weekday()))
    next_week_end = this_week_end + timedelta(days=7)
    
    due_date_counts = {
        'Overdue': sum(1 for task in tasks if task.due_date and task.due_date.date() < today and not task.completed),
        'Today': sum(1 for task in tasks if task.due_date and task.due_date.date() == today and not task.completed),
        'This Week': sum(1 for task in tasks if task.due_date and today < task.due_date.date() <= this_week_end and not task.completed),
        'Next Week': sum(1 for task in tasks if task.due_date and this_week_end < task.due_date.date() <= next_week_end and not task.completed),
        'Future': sum(1 for task in tasks if task.due_date and task.due_date.date() > next_week_end and not task.completed),
        'No Due Date': sum(1 for task in tasks if not task.due_date and not task.completed)
    }
    
    # Generate charts
    charts = generate_charts(tasks, priority_counts, due_date_counts, completion_rate)
    
    return render_template('analytics.html', 
                          completion_rate=completion_rate,
                          priority_counts=priority_counts,
                          due_date_counts=due_date_counts,
                          charts=charts)

def generate_charts(tasks, priority_counts, due_date_counts, completion_rate):
    charts = {}
    
    # Create a directory for static images if it doesn't exist
    static_dir = os.path.join('app', 'static', 'img')
    os.makedirs(static_dir, exist_ok=True)
    
    # Priority distribution pie chart
    plt.figure(figsize=(8, 6))
    plt.pie(priority_counts.values(), labels=priority_counts.keys(), autopct='%1.1f%%', startangle=90)
    plt.axis('equal')
    plt.title('Tasks by Priority')
    
    # Save to a bytes buffer
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    # Encode to base64 string
    charts['priority_chart'] = base64.b64encode(image_png).decode('utf-8')
    
    # Due date distribution bar chart
    plt.figure(figsize=(10, 6))
    plt.bar(due_date_counts.keys(), due_date_counts.values())
    plt.title('Tasks by Due Date')
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # Save to a bytes buffer
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    # Encode to base64 string
    charts['due_date_chart'] = base64.b64encode(image_png).decode('utf-8')
    
    # Completion rate gauge chart
    plt.figure(figsize=(8, 6))
    plt.pie([completion_rate, 100-completion_rate], labels=['Completed', 'Pending'], 
            colors=['green', 'lightgray'], startangle=90, counterclock=False)
    plt.axis('equal')
    plt.title(f'Task Completion Rate: {completion_rate:.1f}%')
    
    # Save to a bytes buffer
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    # Encode to base64 string
    charts['completion_chart'] = base64.b64encode(image_png).decode('utf-8')
    
    return charts

# API endpoints for analytics
@analytics_bp.route('/api/stats')
@login_required
def api_get_stats():
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    
    # Task completion rate
    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task.completed)
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # Tasks by priority
    priority_counts = {
        'Low': sum(1 for task in tasks if task.priority == 1),
        'Medium': sum(1 for task in tasks if task.priority == 2),
        'High': sum(1 for task in tasks if task.priority == 3)
    }
    
    # Tasks by status
    status_counts = {
        'Completed': completed_tasks,
        'Pending': total_tasks - completed_tasks
    }
    
    return jsonify({
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'completion_rate': completion_rate,
        'priority_distribution': priority_counts,
        'status_distribution': status_counts
    })