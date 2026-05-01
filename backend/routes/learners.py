from flask import Blueprint, request
from database import db
from models import Learner, User, Enrollment, Verification, OpportunityApplication, Course, UserRole
from utils import success_response, error_response, admin_required, token_required, paginate_query
from sqlalchemy import or_, and_
import csv
from io import StringIO

learner_bp = Blueprint('learner', __name__, url_prefix='/api/learners')

@learner_bp.route('/', methods=['GET'])
@admin_required
def get_learners(current_user_id, current_user_role):
    """Get all learners with filters and pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        search = request.args.get('search')
        sort_by = request.args.get('sort_by', 'created_at')
        
        query = Learner.query.join(User)
        
        # Apply filters
        if status:
            query = query.filter(Learner.status == status)
        
        if search:
            query = query.filter(
                or_(
                    User.email.ilike(f'%{search}%'),
                    User.full_name.ilike(f'%{search}%')
                )
            )
        
        # Sorting
        if sort_by == 'name':
            query = query.order_by(User.full_name)
        elif sort_by == 'progress':
            query = query.order_by(Learner.progress_percentage.desc())
        else:
            query = query.order_by(Learner.enrollment_date.desc())
        
        result = paginate_query(query, page, per_page)
        
        # Enhance with full user data
        items = []
        for learner in result['items']:
            user = User.query.get(learner['user_id'])
            learner.update(user.to_dict())
            items.append(learner)
        
        result['items'] = items
        return success_response(result, 'Learners retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve learners: {str(e)}', 500)

@learner_bp.route('/<int:learner_id>', methods=['GET'])
@admin_required
def get_learner(current_user_id, current_user_role, learner_id):
    """Get specific learner details"""
    try:
        learner = Learner.query.get(learner_id)
        
        if not learner:
            return error_response('Learner not found', 404)
        
        user = learner.user
        enrollments = Enrollment.query.filter_by(learner_id=learner_id).all()
        verifications = Verification.query.filter_by(learner_id=learner_id).all()
        applications = OpportunityApplication.query.filter_by(learner_id=learner_id).all()
        
        data = learner.to_dict()
        data.update(user.to_dict())
        data['enrollments'] = [e.to_dict() for e in enrollments]
        data['verifications'] = [v.to_dict() for v in verifications]
        data['applications'] = [a.to_dict() for a in applications]
        
        return success_response(data, 'Learner details retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve learner: {str(e)}', 500)

@learner_bp.route('/', methods=['POST'])
@admin_required
def create_learner(current_user_id, current_user_role):
    """Create a single learner"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        # Check if user exists
        if User.query.filter_by(email=data['email']).first():
            return error_response('Email already exists', 400)
        
        # Create user
        user = User(
            email=data['email'],
            full_name=data.get('full_name', data['email'].split('@')[0]),
            role=UserRole.LEARNER,
            phone=data.get('phone')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.flush()
        
        # Create learner profile
        learner = Learner(user_id=user.id)
        db.session.add(learner)
        db.session.commit()
        
        return success_response(learner.to_dict(), 'Learner created', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to create learner: {str(e)}', 500)

@learner_bp.route('/<int:learner_id>', methods=['PUT'])
@admin_required
def update_learner(current_user_id, current_user_role, learner_id):
    """Update learner information"""
    try:
        learner = Learner.query.get(learner_id)
        
        if not learner:
            return error_response('Learner not found', 404)
        
        data = request.get_json()
        
        # Update user info
        user = learner.user
        if data.get('full_name'):
            user.full_name = data['full_name']
        if data.get('phone'):
            user.phone = data['phone']
        
        # Update learner info
        if data.get('status'):
            learner.status = data['status']
        if 'progress_percentage' in data:
            learner.progress_percentage = data['progress_percentage']
        
        db.session.commit()
        
        return success_response(learner.to_dict(), 'Learner updated')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to update learner: {str(e)}', 500)

@learner_bp.route('/<int:learner_id>', methods=['DELETE'])
@admin_required
def delete_learner(current_user_id, current_user_role, learner_id):
    """Delete a learner"""
    try:
        learner = Learner.query.get(learner_id)
        
        if not learner:
            return error_response('Learner not found', 404)
        
        user = learner.user
        db.session.delete(learner)
        db.session.delete(user)
        db.session.commit()
        
        return success_response(None, 'Learner deleted')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to delete learner: {str(e)}', 500)

@learner_bp.route('/bulk-upload', methods=['POST'])
@admin_required
def bulk_upload_learners(current_user_id, current_user_role):
    """Bulk upload learners from CSV"""
    try:
        if 'file' not in request.files:
            return error_response('No file provided', 400)
        
        file = request.files['file']
        
        if file.filename == '':
            return error_response('No file selected', 400)
        
        if not file.filename.endswith('.csv'):
            return error_response('Only CSV files allowed', 400)
        
        # Parse CSV
        stream = StringIO(file.stream.read().decode("UTF-8"), newline=None)
        csv_reader = csv.DictReader(stream)
        
        created_count = 0
        errors = []
        
        for idx, row in enumerate(csv_reader, 1):
            try:
                email = row.get('email', '').strip()
                full_name = row.get('full_name', '').strip()
                phone = row.get('phone', '').strip()
                
                if not email:
                    errors.append(f'Row {idx}: Email is required')
                    continue
                
                # Check if user exists
                if User.query.filter_by(email=email).first():
                    errors.append(f'Row {idx}: Email already exists')
                    continue
                
                # Create user
                user = User(
                    email=email,
                    full_name=full_name or email.split('@')[0],
                    role=UserRole.LEARNER,
                    phone=phone
                )
                # Set default password
                user.set_password('DefaultPassword123!')
                
                db.session.add(user)
                db.session.flush()
                
                # Create learner
                learner = Learner(user_id=user.id)
                db.session.add(learner)
                created_count += 1
            
            except Exception as e:
                errors.append(f'Row {idx}: {str(e)}')
        
        db.session.commit()
        
        return success_response({
            'created': created_count,
            'errors': errors,
            'total_rows': idx
        }, 'Bulk upload completed')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Bulk upload failed: {str(e)}', 500)

@learner_bp.route('/stats', methods=['GET'])
@admin_required
def get_learner_stats(current_user_id, current_user_role):
    """Get learner statistics"""
    try:
        total_learners = Learner.query.count()
        active_learners = Learner.query.filter_by(status='active').count()
        inactive_learners = Learner.query.filter_by(status='inactive').count()
        
        # Average progress
        avg_progress = db.session.query(
            db.func.avg(Learner.progress_percentage)
        ).scalar() or 0
        
        # Total enrolled
        total_enrollments = Enrollment.query.count()
        completed_enrollments = Enrollment.query.filter_by(status='completed').count()
        
        return success_response({
            'total_learners': total_learners,
            'active_learners': active_learners,
            'inactive_learners': inactive_learners,
            'average_progress': float(avg_progress),
            'total_enrollments': total_enrollments,
            'completed_enrollments': completed_enrollments,
            'completion_rate': (completed_enrollments / total_enrollments * 100) if total_enrollments > 0 else 0
        }, 'Learner stats retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve stats: {str(e)}', 500)

@learner_bp.route('/<int:learner_id>/enrollments', methods=['GET'])
@token_required
def get_learner_enrollments(current_user_id, current_user_role, learner_id):
    """Get learner's enrollments"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        query = Enrollment.query.filter_by(learner_id=learner_id)
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Enrollments retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve enrollments: {str(e)}', 500)

@learner_bp.route('/<int:learner_id>/progress', methods=['PUT'])
@admin_required
def update_learner_progress(current_user_id, current_user_role, learner_id):
    """Update learner progress"""
    try:
        learner = Learner.query.get(learner_id)
        
        if not learner:
            return error_response('Learner not found', 404)
        
        data = request.get_json()
        
        learner.progress_percentage = data.get('progress_percentage', learner.progress_percentage)
        learner.completed_courses = data.get('completed_courses', learner.completed_courses)
        learner.in_progress_courses = data.get('in_progress_courses', learner.in_progress_courses)
        
        db.session.commit()
        
        return success_response(learner.to_dict(), 'Progress updated')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to update progress: {str(e)}', 500)
