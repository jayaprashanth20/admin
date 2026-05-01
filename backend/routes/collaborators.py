from flask import Blueprint, request
from database import db
from models import Collaborator, User, Course, UserRole
from utils import success_response, error_response, admin_required, token_required, paginate_query
from sqlalchemy import or_

collaborator_bp = Blueprint('collaborator', __name__, url_prefix='/api/collaborators')

@collaborator_bp.route('/', methods=['GET'])
@admin_required
def get_collaborators(current_user_id, current_user_role):
    """Get all collaborators"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        search = request.args.get('search')
        
        query = Collaborator.query.join(User)
        
        if status:
            query = query.filter(Collaborator.status == status)
        
        if search:
            query = query.filter(
                or_(
                    User.email.ilike(f'%{search}%'),
                    User.full_name.ilike(f'%{search}%'),
                    Collaborator.organization.ilike(f'%{search}%')
                )
            )
        
        query = query.order_by(Collaborator.joined_date.desc())
        result = paginate_query(query, page, per_page)
        
        items = []
        for collaborator in result['items']:
            user = User.query.get(collaborator['user_id'])
            collaborator.update(user.to_dict())
            items.append(collaborator)
        
        result['items'] = items
        return success_response(result, 'Collaborators retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve collaborators: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>', methods=['GET'])
@admin_required
def get_collaborator(current_user_id, current_user_role, collaborator_id):
    """Get specific collaborator details"""
    try:
        collaborator = Collaborator.query.get(collaborator_id)
        
        if not collaborator:
            return error_response('Collaborator not found', 404)
        
        user = collaborator.user
        courses = Course.query.filter_by(collaborator_id=collaborator_id).all()
        
        data = collaborator.to_dict()
        data.update(user.to_dict())
        data['courses'] = [c.to_dict() for c in courses]
        data['total_courses'] = len(courses)
        
        return success_response(data, 'Collaborator details retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve collaborator: {str(e)}', 500)

@collaborator_bp.route('/', methods=['POST'])
@admin_required
def create_collaborator(current_user_id, current_user_role):
    """Create a collaborator"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        if User.query.filter_by(email=data['email']).first():
            return error_response('Email already exists', 400)
        
        user = User(
            email=data['email'],
            full_name=data.get('full_name', data['email'].split('@')[0]),
            role=UserRole.COLLABORATOR,
            phone=data.get('phone')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.flush()
        
        collaborator = Collaborator(
            user_id=user.id,
            organization=data.get('organization'),
            role=data.get('job_role'),
            status=data.get('status', 'pending')
        )
        db.session.add(collaborator)
        db.session.commit()
        
        return success_response(collaborator.to_dict(), 'Collaborator created', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to create collaborator: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>', methods=['PUT'])
@admin_required
def update_collaborator(current_user_id, current_user_role, collaborator_id):
    """Update collaborator information"""
    try:
        collaborator = Collaborator.query.get(collaborator_id)
        
        if not collaborator:
            return error_response('Collaborator not found', 404)
        
        data = request.get_json()
        
        user = collaborator.user
        if data.get('full_name'):
            user.full_name = data['full_name']
        if data.get('phone'):
            user.phone = data['phone']
        
        if data.get('organization'):
            collaborator.organization = data['organization']
        if data.get('role'):
            collaborator.role = data['role']
        if data.get('status'):
            collaborator.status = data['status']
        
        db.session.commit()
        
        return success_response(collaborator.to_dict(), 'Collaborator updated')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to update collaborator: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>', methods=['DELETE'])
@admin_required
def delete_collaborator(current_user_id, current_user_role, collaborator_id):
    """Delete a collaborator"""
    try:
        collaborator = Collaborator.query.get(collaborator_id)
        
        if not collaborator:
            return error_response('Collaborator not found', 404)
        
        user = collaborator.user
        db.session.delete(collaborator)
        db.session.delete(user)
        db.session.commit()
        
        return success_response(None, 'Collaborator deleted')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to delete collaborator: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>/courses', methods=['GET'])
@admin_required
def get_collaborator_courses(current_user_id, current_user_role, collaborator_id):
    """Get collaborator's courses"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        
        query = Course.query.filter_by(collaborator_id=collaborator_id)
        
        if status:
            query = query.filter_by(status=status)
        
        query = query.order_by(Course.created_at.desc())
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Courses retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve courses: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>/approve', methods=['POST'])
@admin_required
def approve_collaborator(current_user_id, current_user_role, collaborator_id):
    """Approve a pending collaborator"""
    try:
        collaborator = Collaborator.query.get(collaborator_id)
        
        if not collaborator:
            return error_response('Collaborator not found', 404)
        
        collaborator.status = 'active'
        db.session.commit()
        
        return success_response(collaborator.to_dict(), 'Collaborator approved')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to approve collaborator: {str(e)}', 500)

@collaborator_bp.route('/<int:collaborator_id>/reject', methods=['POST'])
@admin_required
def reject_collaborator(current_user_id, current_user_role, collaborator_id):
    """Reject a pending collaborator"""
    try:
        collaborator = Collaborator.query.get(collaborator_id)
        
        if not collaborator:
            return error_response('Collaborator not found', 404)
        
        collaborator.status = 'inactive'
        db.session.commit()
        
        return success_response(collaborator.to_dict(), 'Collaborator rejected')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to reject collaborator: {str(e)}', 500)

@collaborator_bp.route('/stats', methods=['GET'])
@admin_required
def get_collaborator_stats(current_user_id, current_user_role):
    """Get collaborator statistics"""
    try:
        total_collaborators = Collaborator.query.count()
        active_collaborators = Collaborator.query.filter_by(status='active').count()
        pending_collaborators = Collaborator.query.filter_by(status='pending').count()
        
        total_courses = Course.query.count()
        published_courses = Course.query.filter_by(status='published').count()
        
        return success_response({
            'total_collaborators': total_collaborators,
            'active_collaborators': active_collaborators,
            'pending_collaborators': pending_collaborators,
            'total_courses': total_courses,
            'published_courses': published_courses
        }, 'Collaborator stats retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve stats: {str(e)}', 500)
