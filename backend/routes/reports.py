from flask import Blueprint, request
from database import db
from models import (
    Learner, Verifier, Collaborator, Course, Enrollment,
    Verification, Opportunity, OpportunityApplication, User
)
from utils import success_response, error_response, admin_required
from sqlalchemy import func, and_
from datetime import datetime, timedelta

reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')

@reports_bp.route('/enrollment-report', methods=['GET'])
@admin_required
def get_enrollment_report(current_user_id, current_user_role):
    """Get enrollment report"""
    try:
        period = request.args.get('period', 'monthly')  # weekly, monthly, quarterly
        
        enrollments_by_course = db.session.query(
            Course.title,
            func.count(Enrollment.id).label('count')
        ).join(Enrollment).group_by(Course.title).all()
        
        enrollments_by_status = db.session.query(
            Enrollment.status,
            func.count(Enrollment.id).label('count')
        ).group_by(Enrollment.status).all()
        
        return success_response({
            'by_course': [{'course': c[0], 'count': c[1]} for c in enrollments_by_course],
            'by_status': [{'status': s[0], 'count': s[1]} for s in enrollments_by_status]
        }, 'Enrollment report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve enrollment report: {str(e)}', 500)

@reports_bp.route('/learner-progress-report', methods=['GET'])
@admin_required
def get_learner_progress_report(current_user_id, current_user_role):
    """Get learner progress report"""
    try:
        # Learners by progress bracket
        progress_brackets = [
            (0, 25),
            (25, 50),
            (50, 75),
            (75, 100)
        ]
        
        progress_data = []
        for min_p, max_p in progress_brackets:
            count = Learner.query.filter(
                and_(
                    Learner.progress_percentage >= min_p,
                    Learner.progress_percentage < max_p
                )
            ).count()
            progress_data.append({
                'bracket': f'{min_p}-{max_p}%',
                'count': count
            })
        
        # Top learners
        top_learners = db.session.query(
            User.full_name,
            Learner.progress_percentage,
            Learner.completed_courses
        ).join(Learner).order_by(
            Learner.progress_percentage.desc()
        ).limit(10).all()
        
        return success_response({
            'progress_distribution': progress_data,
            'top_learners': [
                {
                    'name': l[0],
                    'progress': l[1],
                    'completed_courses': l[2]
                } for l in top_learners
            ]
        }, 'Learner progress report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve learner progress report: {str(e)}', 500)

@reports_bp.route('/course-performance-report', methods=['GET'])
@admin_required
def get_course_performance_report(current_user_id, current_user_role):
    """Get course performance report"""
    try:
        courses = db.session.query(
            Course.id,
            Course.title,
            func.count(Enrollment.id).label('enrollments'),
            func.sum(
                func.case(
                    [(Enrollment.status == 'completed', 1)],
                    else_=0
                )
            ).label('completions')
        ).outerjoin(Enrollment).group_by(Course.id, Course.title).all()
        
        course_data = []
        for course_id, title, enrollments, completions in courses:
            completion_rate = (completions / enrollments * 100) if enrollments and completions else 0
            course_data.append({
                'id': course_id,
                'title': title,
                'enrollments': enrollments or 0,
                'completions': completions or 0,
                'completion_rate': float(completion_rate)
            })
        
        return success_response(course_data, 'Course performance report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve course performance report: {str(e)}', 500)

@reports_bp.route('/verification-report', methods=['GET'])
@admin_required
def get_verification_report(current_user_id, current_user_role):
    """Get verification/assessment report"""
    try:
        # Verifications by status
        verification_status = db.session.query(
            Verification.status,
            func.count(Verification.id).label('count')
        ).group_by(Verification.status).all()
        
        # Average approval rate
        avg_approval = db.session.query(
            func.avg(Verifier.approval_rate)
        ).scalar() or 0
        
        # Top verifiers
        top_verifiers = db.session.query(
            User.full_name,
            Verifier.approval_rate,
            Verifier.verification_count
        ).join(Verifier).order_by(
            Verifier.approval_rate.desc()
        ).limit(10).all()
        
        return success_response({
            'by_status': [{'status': s[0], 'count': s[1]} for s in verification_status],
            'average_approval_rate': float(avg_approval),
            'top_verifiers': [
                {
                    'name': v[0],
                    'approval_rate': v[1],
                    'verification_count': v[2]
                } for v in top_verifiers
            ]
        }, 'Verification report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve verification report: {str(e)}', 500)

@reports_bp.route('/opportunity-report', methods=['GET'])
@admin_required
def get_opportunity_report(current_user_id, current_user_role):
    """Get opportunity report"""
    try:
        # Applications by status
        app_status = db.session.query(
            OpportunityApplication.status,
            func.count(OpportunityApplication.id).label('count')
        ).group_by(OpportunityApplication.status).all()
        
        # Top opportunities by applications
        top_opportunities = db.session.query(
            Opportunity.title,
            func.count(OpportunityApplication.id).label('app_count')
        ).outerjoin(OpportunityApplication).group_by(
            Opportunity.id, Opportunity.title
        ).order_by(db.desc('app_count')).limit(10).all()
        
        return success_response({
            'applications_by_status': [
                {'status': s[0], 'count': s[1]} for s in app_status
            ],
            'top_opportunities': [
                {
                    'title': o[0],
                    'applications': o[1]
                } for o in top_opportunities
            ]
        }, 'Opportunity report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve opportunity report: {str(e)}', 500)

@reports_bp.route('/user-activity-report', methods=['GET'])
@admin_required
def get_user_activity_report(current_user_id, current_user_role):
    """Get user activity report"""
    try:
        days = request.args.get('days', 30, type=int)
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # New users over time
        new_users_by_day = db.session.query(
            func.date(User.created_at).label('date'),
            UserRole,
            func.count(User.id).label('count')
        ).filter(User.created_at >= start_date).group_by(
            func.date(User.created_at), User.role
        ).all()
        
        # Active users
        active_learners = Learner.query.filter_by(status='active').count()
        active_verifiers = Verifier.query.filter_by(status='active').count()
        active_collaborators = Collaborator.query.filter_by(status='active').count()
        
        return success_response({
            'new_users_by_day': [
                {
                    'date': str(d[0]),
                    'role': d[1].value if d[1] else None,
                    'count': d[2]
                } for d in new_users_by_day
            ],
            'active_users': {
                'learners': active_learners,
                'verifiers': active_verifiers,
                'collaborators': active_collaborators
            }
        }, 'User activity report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve user activity report: {str(e)}', 500)

@reports_bp.route('/summary-report', methods=['GET'])
@admin_required
def get_summary_report(current_user_id, current_user_role):
    """Get comprehensive summary report"""
    try:
        # Count all entities
        total_users = User.query.count()
        total_learners = Learner.query.count()
        total_verifiers = Verifier.query.count()
        total_collaborators = Collaborator.query.count()
        total_courses = Course.query.count()
        total_enrollments = Enrollment.query.count()
        total_verifications = Verification.query.count()
        total_opportunities = Opportunity.query.count()
        total_applications = OpportunityApplication.query.count()
        
        # Calculate rates
        avg_progress = db.session.query(
            func.avg(Learner.progress_percentage)
        ).scalar() or 0
        
        completion_rate = (
            Enrollment.query.filter_by(status='completed').count() / total_enrollments * 100
        ) if total_enrollments > 0 else 0
        
        approval_rate = (
            Verification.query.filter_by(status='approved').count() / total_verifications * 100
        ) if total_verifications > 0 else 0
        
        return success_response({
            'total_users': total_users,
            'total_learners': total_learners,
            'total_verifiers': total_verifiers,
            'total_collaborators': total_collaborators,
            'total_courses': total_courses,
            'total_enrollments': total_enrollments,
            'total_verifications': total_verifications,
            'total_opportunities': total_opportunities,
            'total_applications': total_applications,
            'average_learner_progress': float(avg_progress),
            'enrollment_completion_rate': float(completion_rate),
            'verification_approval_rate': float(approval_rate)
        }, 'Summary report retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve summary report: {str(e)}', 500)

@reports_bp.route('/export', methods=['GET'])
@admin_required
def export_report(current_user_id, current_user_role):
    """Export report as CSV or JSON"""
    try:
        report_type = request.args.get('type', 'learners')  # learners, verifiers, courses, etc.
        format_type = request.args.get('format', 'json')  # json, csv
        
        # For now, return JSON with data that can be exported
        if report_type == 'learners':
            learners = Learner.query.all()
            data = [l.to_dict() for l in learners]
        elif report_type == 'verifiers':
            verifiers = Verifier.query.all()
            data = [v.to_dict() for v in verifiers]
        elif report_type == 'courses':
            courses = Course.query.all()
            data = [c.to_dict() for c in courses]
        else:
            return error_response('Invalid report type', 400)
        
        return success_response({
            'type': report_type,
            'format': format_type,
            'data': data
        }, 'Report exported')
    
    except Exception as e:
        return error_response(f'Failed to export report: {str(e)}', 500)
