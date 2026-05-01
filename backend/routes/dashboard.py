from flask import Blueprint, request
from database import db
from models import (
    User, Learner, Verifier, Collaborator, Course, Enrollment,
    Verification, Opportunity, OpportunityApplication
)
from utils import success_response, error_response, admin_required
from sqlalchemy import func, and_
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

@dashboard_bp.route('/stats', methods=['GET'])
@admin_required
def get_dashboard_stats(current_user_id, current_user_role):
    """Get main dashboard statistics"""
    try:
        # User counts
        total_learners = Learner.query.count()
        total_verifiers = Verifier.query.count()
        total_collaborators = Collaborator.query.count()
        
        # Course stats
        total_courses = Course.query.count()
        active_courses = Course.query.filter_by(status='published').count()
        
        # Enrollment stats
        total_enrollments = Enrollment.query.count()
        completed_enrollments = Enrollment.query.filter_by(status='completed').count()
        in_progress_enrollments = Enrollment.query.filter_by(status='in_progress').count()
        
        # Verification stats
        total_verifications = Verification.query.count()
        pending_verifications = Verification.query.filter_by(status='pending').count()
        approved_verifications = Verification.query.filter_by(status='approved').count()
        
        # Opportunity stats
        total_opportunities = Opportunity.query.count()
        open_opportunities = Opportunity.query.filter_by(status='open').count()
        total_applications = OpportunityApplication.query.count()
        
        # Activity (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        new_learners_week = Learner.query.filter(
            Learner.enrollment_date >= week_ago
        ).count()
        
        new_enrollments_week = Enrollment.query.filter(
            Enrollment.enrollment_date >= week_ago
        ).count()
        
        completion_rate = (completed_enrollments / total_enrollments * 100) if total_enrollments > 0 else 0
        
        return success_response({
            'learners': {
                'total': total_learners,
                'new_this_week': new_learners_week
            },
            'verifiers': {
                'total': total_verifiers
            },
            'collaborators': {
                'total': total_collaborators
            },
            'courses': {
                'total': total_courses,
                'active': active_courses
            },
            'enrollments': {
                'total': total_enrollments,
                'completed': completed_enrollments,
                'in_progress': in_progress_enrollments,
                'completion_rate': float(completion_rate),
                'new_this_week': new_enrollments_week
            },
            'verifications': {
                'total': total_verifications,
                'pending': pending_verifications,
                'approved': approved_verifications
            },
            'opportunities': {
                'total': total_opportunities,
                'open': open_opportunities,
                'applications': total_applications
            }
        }, 'Dashboard stats retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve dashboard stats: {str(e)}', 500)

@dashboard_bp.route('/activity-chart', methods=['GET'])
@admin_required
def get_activity_chart(current_user_id, current_user_role):
    """Get activity chart data for analytics"""
    try:
        period = request.args.get('period', 'daily')  # daily, weekly, monthly, quarterly, yearly
        
        if period == 'daily':
            # Last 7 days
            data = []
            for i in range(6, -1, -1):
                date = datetime.utcnow() - timedelta(days=i)
                start = date.replace(hour=0, minute=0, second=0)
                end = date.replace(hour=23, minute=59, second=59)
                
                enrollments = Enrollment.query.filter(
                    and_(Enrollment.enrollment_date >= start, Enrollment.enrollment_date <= end)
                ).count()
                
                data.append({
                    'date': date.strftime('%m-%d'),
                    'enrollments': enrollments
                })
        
        elif period == 'weekly':
            # Last 4 weeks
            data = []
            for i in range(3, -1, -1):
                start_date = datetime.utcnow() - timedelta(weeks=i+1)
                end_date = datetime.utcnow() - timedelta(weeks=i)
                
                enrollments = Enrollment.query.filter(
                    and_(Enrollment.enrollment_date >= start_date, Enrollment.enrollment_date <= end_date)
                ).count()
                
                data.append({
                    'week': f'Week {i+1}',
                    'enrollments': enrollments
                })
        
        elif period == 'monthly':
            # Last 6 months
            data = []
            for i in range(5, -1, -1):
                start_date = datetime.utcnow() - timedelta(days=30*i+30)
                end_date = datetime.utcnow() - timedelta(days=30*i)
                
                enrollments = Enrollment.query.filter(
                    and_(Enrollment.enrollment_date >= start_date, Enrollment.enrollment_date <= end_date)
                ).count()
                
                month_name = (datetime.utcnow() - timedelta(days=30*i)).strftime('%b')
                data.append({
                    'month': month_name,
                    'enrollments': enrollments
                })
        
        return success_response({
            'period': period,
            'data': data
        }, 'Activity chart data retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve activity data: {str(e)}', 500)

@dashboard_bp.route('/top-courses', methods=['GET'])
@admin_required
def get_top_courses(current_user_id, current_user_role):
    """Get top performing courses"""
    try:
        limit = request.args.get('limit', 5, type=int)
        
        # Get courses with enrollment counts
        courses = db.session.query(
            Course.id,
            Course.title,
            func.count(Enrollment.id).label('enrollment_count')
        ).outerjoin(Enrollment).group_by(Course.id, Course.title).order_by(
            db.desc('enrollment_count')
        ).limit(limit).all()
        
        result = []
        for course_id, title, enrollment_count in courses:
            # Get completion rate
            total = Enrollment.query.filter_by(course_id=course_id).count()
            completed = Enrollment.query.filter_by(course_id=course_id, status='completed').count()
            completion_rate = (completed / total * 100) if total > 0 else 0
            
            result.append({
                'id': course_id,
                'title': title,
                'enrollments': enrollment_count,
                'completion_rate': float(completion_rate)
            })
        
        return success_response(result, 'Top courses retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve top courses: {str(e)}', 500)

@dashboard_bp.route('/pending-tasks', methods=['GET'])
@admin_required
def get_pending_tasks(current_user_id, current_user_role):
    """Get pending tasks/verifications that need admin attention"""
    try:
        pending_verifications = Verification.query.filter_by(status='pending').count()
        pending_courses = Course.query.filter_by(status='draft').count()
        
        return success_response({
            'pending_verifications': pending_verifications,
            'pending_courses': pending_courses,
            'total_pending': pending_verifications + pending_courses
        }, 'Pending tasks retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve pending tasks: {str(e)}', 500)

@dashboard_bp.route('/recent-activity', methods=['GET'])
@admin_required
def get_recent_activity(current_user_id, current_user_role):
    """Get recent activity logs"""
    try:
        limit = request.args.get('limit', 10, type=int)
        
        # Get recent enrollments
        recent_enrollments = db.session.query(
            'enrollment',
            Enrollment.id,
            User.full_name,
            Course.title,
            Enrollment.enrollment_date
        ).select_entity_from(Enrollment).join(
            Learner, Enrollment.learner_id == Learner.id
        ).join(
            User, Learner.user_id == User.id
        ).join(
            Course, Enrollment.course_id == Course.id
        ).order_by(Enrollment.enrollment_date.desc()).limit(limit).all()
        
        activity = []
        for enrollment in recent_enrollments:
            activity.append({
                'type': 'enrollment',
                'user': enrollment[2],
                'course': enrollment[3],
                'timestamp': enrollment[4].isoformat()
            })
        
        return success_response(activity, 'Recent activity retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve recent activity: {str(e)}', 500)

@dashboard_bp.route('/course-distribution', methods=['GET'])
@admin_required
def get_course_distribution(current_user_id, current_user_role):
    """Get course distribution by status"""
    try:
        published = Course.query.filter_by(status='published').count()
        draft = Course.query.filter_by(status='draft').count()
        archived = Course.query.filter_by(status='archived').count()
        
        return success_response({
            'published': published,
            'draft': draft,
            'archived': archived
        }, 'Course distribution retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve course distribution: {str(e)}', 500)
