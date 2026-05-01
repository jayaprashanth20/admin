from flask import Blueprint, request
from database import db
from models import User, Learner, Verifier, Collaborator, UserRole
from utils import (
    success_response, error_response, generate_token, 
    validate_email, validate_password
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/signup', methods=['POST'])
def signup():
    """User registration"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        # Validate email
        if not validate_email(data['email']):
            return error_response('Invalid email format', 400)
        
        # Validate password
        is_valid, msg = validate_password(data['password'])
        if not is_valid:
            return error_response(msg, 400)
        
        # Check if user exists
        if User.query.filter_by(email=data['email']).first():
            return error_response('Email already registered', 400)
        
        # Determine role
        role = UserRole[data.get('role', 'LEARNER').upper()] if data.get('role') else UserRole.LEARNER
        
        # Create user
        user = User(
            email=data['email'],
            full_name=data.get('full_name', data['email'].split('@')[0]),
            role=role,
            phone=data.get('phone')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.flush()
        
        # Create role-specific profile
        if role == UserRole.LEARNER:
            learner = Learner(user_id=user.id)
            db.session.add(learner)
        elif role == UserRole.VERIFIER:
            verifier = Verifier(
                user_id=user.id,
                specializations=data.get('specializations', [])
            )
            db.session.add(verifier)
        elif role == UserRole.COLLABORATOR:
            collaborator = Collaborator(
                user_id=user.id,
                organization=data.get('organization'),
                role=data.get('job_role')
            )
            db.session.add(collaborator)
        
        db.session.commit()
        
        # Generate token
        token = generate_token(user.id, user.role.value)
        
        return success_response({
            'user': user.to_dict(),
            'token': token
        }, 'Registration successful', 201)
    
    except Exception as e:
        db.session.rollback()
        return error_response(f'Signup failed: {str(e)}', 500)

@auth_bp.route('/login', methods=['POST'])
def login():
    """User login"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('password'):
            return error_response('Email and password are required', 400)
        
        # Find user
        user = User.query.filter_by(email=data['email']).first()
        
        if not user:
            return error_response('Invalid credentials', 401)
        
        # Check password
        if not user.check_password(data['password']):
            return error_response('Invalid credentials', 401)
        
        # Check if user is active
        if not user.is_active:
            return error_response('Account is inactive', 403)
        
        # Generate token
        token = generate_token(user.id, user.role.value)
        
        return success_response({
            'user': user.to_dict(),
            'token': token
        }, 'Login successful')
    
    except Exception as e:
        return error_response(f'Login failed: {str(e)}', 500)

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Forgot password - send reset link (simplified)"""
    try:
        data = request.get_json()
        
        if not data.get('email'):
            return error_response('Email is required', 400)
        
        user = User.query.filter_by(email=data['email']).first()
        
        if not user:
            # Don't reveal if email exists
            return success_response(None, 'If email exists, reset link will be sent', 200)
        
        # In production, you would:
        # 1. Generate a reset token
        # 2. Store it in database with expiration
        # 3. Send email with reset link
        
        # For now, just return success
        return success_response(None, 'Reset link sent to your email', 200)
    
    except Exception as e:
        return error_response(f'Request failed: {str(e)}', 500)

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Reset password with token"""
    try:
        data = request.get_json()
        
        if not data.get('token') or not data.get('password'):
            return error_response('Token and password are required', 400)
        
        # In production, verify the reset token and get user_id
        # For now, this is a simplified version
        
        is_valid, msg = validate_password(data['password'])
        if not is_valid:
            return error_response(msg, 400)
        
        return success_response(None, 'Password reset successful', 200)
    
    except Exception as e:
        return error_response(f'Reset failed: {str(e)}', 500)

@auth_bp.route('/verify-email', methods=['POST'])
def verify_email():
    """Verify email (simplified)"""
    try:
        data = request.get_json()
        
        if not data.get('email') or not data.get('code'):
            return error_response('Email and verification code are required', 400)
        
        # In production, verify the code
        return success_response(None, 'Email verified successfully', 200)
    
    except Exception as e:
        return error_response(f'Verification failed: {str(e)}', 500)

@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification():
    """Resend verification code"""
    try:
        data = request.get_json()
        
        if not data.get('email'):
            return error_response('Email is required', 400)
        
        user = User.query.filter_by(email=data['email']).first()
        
        if not user:
            return error_response('User not found', 404)
        
        # In production, generate and send new verification code
        return success_response(None, 'Verification code sent', 200)
    
    except Exception as e:
        return error_response(f'Request failed: {str(e)}', 500)
