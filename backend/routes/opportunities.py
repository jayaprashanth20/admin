from flask import Blueprint, request
from database import db
from models import Opportunity, OpportunityApplication, Collaborator, Learner, User
from utils import success_response, error_response, admin_required, token_required, paginate_query
from sqlalchemy import or_
from datetime import datetime

opportunity_bp = Blueprint('opportunity', __name__, url_prefix='/api/opportunities')

@opportunity_bp.route('/', methods=['GET'])
@admin_required
def get_opportunities(current_user_id, current_user_role):
    """Get all opportunities"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        category = request.args.get('category')
        search = request.args.get('search')
        
        query = Opportunity.query
        
        if status:
            query = query.filter(Opportunity.status == status)
        
        if category:
            query = query.filter(Opportunity.category == category)
        
        if search:
            query = query.filter(
                or_(
                    Opportunity.title.ilike(f'%{search}%'),
                    Opportunity.description.ilike(f'%{search}%')
                )
            )
        
        query = query.order_by(Opportunity.created_at.desc())
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Opportunities retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve opportunities: {str(e)}', 500)

@opportunity_bp.route('/<int:opportunity_id>', methods=['GET'])
@admin_required
def get_opportunity(current_user_id, current_user_role, opportunity_id):
    """Get specific opportunity details"""
    try:
        opportunity = Opportunity.query.get(opportunity_id)
        
        if not opportunity:
            return error_response('Opportunity not found', 404)
        
        applications = OpportunityApplication.query.filter_by(
            opportunity_id=opportunity_id
        ).all()
        
        data = opportunity.to_dict()
        data['applications'] = [a.to_dict() for a in applications]
        
        if opportunity.posted_by:
            poster = opportunity.posted_by
            data['posted_by'] = {
                'id': poster.id,
                'name': poster.user.full_name,
                'organization': poster.organization
            }
        
        return success_response(data, 'Opportunity details retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve opportunity: {str(e)}', 500)

@opportunity_bp.route('/', methods=['POST'])
@admin_required
def create_opportunity(current_user_id, current_user_role):
    """Create a new opportunity"""
    try:
        data = request.get_json()
        
        if not data.get('title') or not data.get('description'):
            return error_response('Title and description are required', 400)
        
        # Get collaborator
        if not data.get('posted_by_id'):
            collaborator = Collaborator.query.first()
            if not collaborator:
                return error_response('No collaborators available', 400)
            posted_by_id = collaborator.id
        else:
            posted_by_id = data.get('posted_by_id')
        
        opportunity = Opportunity(
            title=data.get('title'),
            description=data.get('description'),
            category=data.get('category'),
            required_skills=data.get('required_skills', []),
            prerequisites=data.get('prerequisites', []),
            duration=data.get('duration'),
            start_date=datetime.fromisoformat(data['start_date']) if data.get('start_date') else None,
            end_date=datetime.fromisoformat(data['end_date']) if data.get('end_date') else None,
            posted_by_id=posted_by_id,
            status=data.get('status', 'open')
        )
        
        db.session.add(opportunity)
        db.session.commit()
        
        return success_response(opportunity.to_dict(), 'Opportunity created', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to create opportunity: {str(e)}', 500)

@opportunity_bp.route('/<int:opportunity_id>', methods=['PUT'])
@admin_required
def update_opportunity(current_user_id, current_user_role, opportunity_id):
    """Update opportunity"""
    try:
        opportunity = Opportunity.query.get(opportunity_id)
        
        if not opportunity:
            return error_response('Opportunity not found', 404)
        
        data = request.get_json()
        
        if data.get('title'):
            opportunity.title = data['title']
        if data.get('description'):
            opportunity.description = data['description']
        if data.get('category'):
            opportunity.category = data['category']
        if data.get('required_skills'):
            opportunity.required_skills = data['required_skills']
        if data.get('prerequisites'):
            opportunity.prerequisites = data['prerequisites']
        if data.get('duration'):
            opportunity.duration = data['duration']
        if data.get('status'):
            opportunity.status = data['status']
        if data.get('start_date'):
            opportunity.start_date = datetime.fromisoformat(data['start_date'])
        if data.get('end_date'):
            opportunity.end_date = datetime.fromisoformat(data['end_date'])
        
        db.session.commit()
        
        return success_response(opportunity.to_dict(), 'Opportunity updated')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to update opportunity: {str(e)}', 500)

@opportunity_bp.route('/<int:opportunity_id>', methods=['DELETE'])
@admin_required
def delete_opportunity(current_user_id, current_user_role, opportunity_id):
    """Delete opportunity"""
    try:
        opportunity = Opportunity.query.get(opportunity_id)
        
        if not opportunity:
            return error_response('Opportunity not found', 404)
        
        db.session.delete(opportunity)
        db.session.commit()
        
        return success_response(None, 'Opportunity deleted')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to delete opportunity: {str(e)}', 500)

@opportunity_bp.route('/<int:opportunity_id>/applications', methods=['GET'])
@admin_required
def get_opportunity_applications(current_user_id, current_user_role, opportunity_id):
    """Get applications for an opportunity"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        
        query = OpportunityApplication.query.filter_by(opportunity_id=opportunity_id)
        
        if status:
            query = query.filter_by(status=status)
        
        query = query.order_by(OpportunityApplication.application_date.desc())
        result = paginate_query(query, page, per_page)
        
        # Enhance with learner details
        items = []
        for app in result['items']:
            learner = Learner.query.get(app['learner_id'])
            if learner:
                user = learner.user
                app['learner_name'] = user.full_name
                app['learner_email'] = user.email
            items.append(app)
        
        result['items'] = items
        return success_response(result, 'Applications retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve applications: {str(e)}', 500)

@opportunity_bp.route('/<int:opportunity_id>/apply', methods=['POST'])
@token_required
def apply_to_opportunity(current_user_id, current_user_role, opportunity_id):
    """Apply to an opportunity"""
    try:
        opportunity = Opportunity.query.get(opportunity_id)
        
        if not opportunity:
            return error_response('Opportunity not found', 404)
        
        # Get learner
        learner = Learner.query.filter_by(user_id=current_user_id).first()
        
        if not learner:
            return error_response('Learner profile not found', 404)
        
        # Check if already applied
        existing_app = OpportunityApplication.query.filter_by(
            opportunity_id=opportunity_id,
            learner_id=learner.id
        ).first()
        
        if existing_app:
            return error_response('Already applied to this opportunity', 400)
        
        # Create application
        application = OpportunityApplication(
            opportunity_id=opportunity_id,
            learner_id=learner.id
        )
        
        db.session.add(application)
        opportunity.applicant_count += 1
        db.session.commit()
        
        return success_response(application.to_dict(), 'Application submitted', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to apply: {str(e)}', 500)

@opportunity_bp.route('/applications/<int:application_id>/approve', methods=['POST'])
@admin_required
def approve_application(current_user_id, current_user_role, application_id):
    """Approve an application"""
    try:
        application = OpportunityApplication.query.get(application_id)
        
        if not application:
            return error_response('Application not found', 404)
        
        application.status = 'accepted'
        db.session.commit()
        
        return success_response(application.to_dict(), 'Application approved')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to approve application: {str(e)}', 500)

@opportunity_bp.route('/applications/<int:application_id>/reject', methods=['POST'])
@admin_required
def reject_application(current_user_id, current_user_role, application_id):
    """Reject an application"""
    try:
        application = OpportunityApplication.query.get(application_id)
        
        if not application:
            return error_response('Application not found', 404)
        
        application.status = 'rejected'
        db.session.commit()
        
        return success_response(application.to_dict(), 'Application rejected')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to reject application: {str(e)}', 500)

@opportunity_bp.route('/stats', methods=['GET'])
@admin_required
def get_opportunity_stats(current_user_id, current_user_role):
    """Get opportunity statistics"""
    try:
        total_opportunities = Opportunity.query.count()
        open_opportunities = Opportunity.query.filter_by(status='open').count()
        closed_opportunities = Opportunity.query.filter_by(status='closed').count()
        
        total_applications = OpportunityApplication.query.count()
        accepted_applications = OpportunityApplication.query.filter_by(status='accepted').count()
        rejected_applications = OpportunityApplication.query.filter_by(status='rejected').count()
        
        return success_response({
            'total_opportunities': total_opportunities,
            'open_opportunities': open_opportunities,
            'closed_opportunities': closed_opportunities,
            'total_applications': total_applications,
            'accepted_applications': accepted_applications,
            'rejected_applications': rejected_applications,
            'acceptance_rate': (accepted_applications / total_applications * 100) if total_applications > 0 else 0
        }, 'Opportunity stats retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve stats: {str(e)}', 500)
