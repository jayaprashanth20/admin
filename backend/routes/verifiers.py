from flask import Blueprint, request
from database import db
from models import Verifier, User, Verification, UserRole
from utils import success_response, error_response, admin_required, token_required, paginate_query
from sqlalchemy import or_
import csv
from io import StringIO

verifier_bp = Blueprint('verifier', __name__, url_prefix='/api/verifiers')

@verifier_bp.route('/', methods=['GET'])
@admin_required
def get_verifiers(current_user_id, current_user_role):
    """Get all verifiers"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        search = request.args.get('search')
        
        query = Verifier.query.join(User)
        
        if status:
            query = query.filter(Verifier.status == status)
        
        if search:
            query = query.filter(
                or_(
                    User.email.ilike(f'%{search}%'),
                    User.full_name.ilike(f'%{search}%')
                )
            )
        
        query = query.order_by(Verifier.joined_date.desc())
        result = paginate_query(query, page, per_page)
        
        # Enhance with user data
        items = []
        for verifier in result['items']:
            user = User.query.get(verifier['user_id'])
            verifier.update(user.to_dict())
            items.append(verifier)
        
        result['items'] = items
        return success_response(result, 'Verifiers retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve verifiers: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>', methods=['GET'])
@admin_required
def get_verifier(current_user_id, current_user_role, verifier_id):
    """Get specific verifier details"""
    try:
        verifier = Verifier.query.get(verifier_id)
        
        if not verifier:
            return error_response('Verifier not found', 404)
        
        user = verifier.user
        verifications = Verification.query.filter_by(verifier_id=verifier_id).all()
        
        data = verifier.to_dict()
        data.update(user.to_dict())
        data['verifications'] = [v.to_dict() for v in verifications]
        data['total_verifications'] = len(verifications)
        
        return success_response(data, 'Verifier details retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve verifier: {str(e)}', 500)

@verifier_bp.route('/', methods=['POST'])
@admin_required
def create_verifier(current_user_id, current_user_role):
    """Create a single verifier"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        if User.query.filter_by(email=data['email']).first():
            return error_response('Email already exists', 400)
        
        # Create user
        user = User(
            email=data['email'],
            full_name=data.get('full_name', data['email'].split('@')[0]),
            role=UserRole.VERIFIER,
            phone=data.get('phone')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.flush()
        
        # Create verifier profile
        verifier = Verifier(
            user_id=user.id,
            specializations=data.get('specializations', [])
        )
        db.session.add(verifier)
        db.session.commit()
        
        return success_response(verifier.to_dict(), 'Verifier created', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to create verifier: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>', methods=['PUT'])
@admin_required
def update_verifier(current_user_id, current_user_role, verifier_id):
    """Update verifier information"""
    try:
        verifier = Verifier.query.get(verifier_id)
        
        if not verifier:
            return error_response('Verifier not found', 404)
        
        data = request.get_json()
        
        user = verifier.user
        if data.get('full_name'):
            user.full_name = data['full_name']
        if data.get('phone'):
            user.phone = data['phone']
        
        if data.get('specializations'):
            verifier.specializations = data['specializations']
        if data.get('status'):
            verifier.status = data['status']
        
        db.session.commit()
        
        return success_response(verifier.to_dict(), 'Verifier updated')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to update verifier: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>', methods=['DELETE'])
@admin_required
def delete_verifier(current_user_id, current_user_role, verifier_id):
    """Delete a verifier"""
    try:
        verifier = Verifier.query.get(verifier_id)
        
        if not verifier:
            return error_response('Verifier not found', 404)
        
        user = verifier.user
        db.session.delete(verifier)
        db.session.delete(user)
        db.session.commit()
        
        return success_response(None, 'Verifier deleted')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to delete verifier: {str(e)}', 500)

@verifier_bp.route('/bulk-upload', methods=['POST'])
@admin_required
def bulk_upload_verifiers(current_user_id, current_user_role):
    """Bulk upload verifiers from CSV"""
    try:
        if 'file' not in request.files:
            return error_response('No file provided', 400)
        
        file = request.files['file']
        
        if not file.filename.endswith('.csv'):
            return error_response('Only CSV files allowed', 400)
        
        stream = StringIO(file.stream.read().decode("UTF-8"), newline=None)
        csv_reader = csv.DictReader(stream)
        
        created_count = 0
        errors = []
        
        for idx, row in enumerate(csv_reader, 1):
            try:
                email = row.get('email', '').strip()
                full_name = row.get('full_name', '').strip()
                phone = row.get('phone', '').strip()
                specializations = row.get('specializations', '').split(',') if row.get('specializations') else []
                
                if not email:
                    errors.append(f'Row {idx}: Email is required')
                    continue
                
                if User.query.filter_by(email=email).first():
                    errors.append(f'Row {idx}: Email already exists')
                    continue
                
                user = User(
                    email=email,
                    full_name=full_name or email.split('@')[0],
                    role=UserRole.VERIFIER,
                    phone=phone
                )
                user.set_password('DefaultPassword123!')
                
                db.session.add(user)
                db.session.flush()
                
                verifier = Verifier(
                    user_id=user.id,
                    specializations=[s.strip() for s in specializations if s.strip()]
                )
                db.session.add(verifier)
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

@verifier_bp.route('/stats', methods=['GET'])
@admin_required
def get_verifier_stats(current_user_id, current_user_role):
    """Get verifier statistics"""
    try:
        total_verifiers = Verifier.query.count()
        active_verifiers = Verifier.query.filter_by(status='active').count()
        
        # Average approval rate
        avg_approval = db.session.query(
            db.func.avg(Verifier.approval_rate)
        ).scalar() or 0
        
        total_verifications = Verification.query.count()
        approved_verifications = Verification.query.filter_by(status='approved').count()
        pending_verifications = Verification.query.filter_by(status='pending').count()
        
        return success_response({
            'total_verifiers': total_verifiers,
            'active_verifiers': active_verifiers,
            'average_approval_rate': float(avg_approval),
            'total_verifications': total_verifications,
            'approved_verifications': approved_verifications,
            'pending_verifications': pending_verifications
        }, 'Verifier stats retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve stats: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>/verifications', methods=['GET'])
@token_required
def get_verifier_verifications(current_user_id, current_user_role, verifier_id):
    """Get verifier's verifications"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status')
        
        query = Verification.query.filter_by(verifier_id=verifier_id)
        
        if status:
            query = query.filter_by(status=status)
        
        query = query.order_by(Verification.submission_date.desc())
        result = paginate_query(query, page, per_page)
        
        return success_response(result, 'Verifications retrieved')
    
    except Exception as e:
        return error_response(f'Failed to retrieve verifications: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>/approve/<int:verification_id>', methods=['POST'])
@admin_required
def approve_verification(current_user_id, current_user_role, verifier_id, verification_id):
    """Approve a verification"""
    try:
        verification = Verification.query.get(verification_id)
        
        if not verification:
            return error_response('Verification not found', 404)
        
        data = request.get_json()
        
        verification.status = 'approved'
        verification.verification_date = db.func.now()
        verification.feedback = data.get('feedback')
        verification.score = data.get('score', 100)
        
        db.session.commit()
        
        return success_response(verification.to_dict(), 'Verification approved')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to approve verification: {str(e)}', 500)

@verifier_bp.route('/<int:verifier_id>/reject/<int:verification_id>', methods=['POST'])
@admin_required
def reject_verification(current_user_id, current_user_role, verifier_id, verification_id):
    """Reject a verification"""
    try:
        verification = Verification.query.get(verification_id)
        
        if not verification:
            return error_response('Verification not found', 404)
        
        data = request.get_json()
        
        verification.status = 'rejected'
        verification.verification_date = db.func.now()
        verification.feedback = data.get('feedback', '')
        
        db.session.commit()
        
        return success_response(verification.to_dict(), 'Verification rejected')
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Failed to reject verification: {str(e)}', 500)
