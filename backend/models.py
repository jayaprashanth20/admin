from database import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import enum

class UserRole(enum.Enum):
    ADMIN = "admin"
    LEARNER = "learner"
    VERIFIER = "verifier"
    COLLABORATOR = "collaborator"

class User(db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=True)
    role = db.Column(db.Enum(UserRole), nullable=False, default=UserRole.LEARNER)
    phone = db.Column(db.String(20), nullable=True)
    avatar_url = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    learner_profile = db.relationship('Learner', backref='user', uselist=False, cascade='all, delete-orphan')
    verifier_profile = db.relationship('Verifier', backref='user', uselist=False, cascade='all, delete-orphan')
    collaborator_profile = db.relationship('Collaborator', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role.value,
            'phone': self.phone,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }

class Learner(db.Model):
    """Learner/Student model"""
    __tablename__ = 'learners'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    enrollment_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='active')  # active, inactive, suspended
    progress_percentage = db.Column(db.Float, default=0)
    total_courses = db.Column(db.Integer, default=0)
    completed_courses = db.Column(db.Integer, default=0)
    in_progress_courses = db.Column(db.Integer, default=0)
    
    # Relationships
    enrollments = db.relationship('Enrollment', backref='learner', cascade='all, delete-orphan')
    verifications = db.relationship('Verification', backref='learner', cascade='all, delete-orphan')
    opportunities = db.relationship('OpportunityApplication', backref='learner', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'email': self.user.email,
            'full_name': self.user.full_name,
            'enrollment_date': self.enrollment_date.isoformat(),
            'status': self.status,
            'progress_percentage': self.progress_percentage,
            'total_courses': self.total_courses,
            'completed_courses': self.completed_courses,
            'in_progress_courses': self.in_progress_courses
        }

class Verifier(db.Model):
    """Verifier model"""
    __tablename__ = 'verifiers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    specializations = db.Column(db.JSON, default=[])  # List of subjects
    verification_count = db.Column(db.Integer, default=0)
    approval_rate = db.Column(db.Float, default=0)
    status = db.Column(db.String(50), default='active')  # active, inactive
    joined_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    verifications = db.relationship('Verification', backref='verifier', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'email': self.user.email,
            'full_name': self.user.full_name,
            'specializations': self.specializations,
            'verification_count': self.verification_count,
            'approval_rate': self.approval_rate,
            'status': self.status,
            'joined_date': self.joined_date.isoformat()
        }

class Collaborator(db.Model):
    """Collaborator model"""
    __tablename__ = 'collaborators'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    organization = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(50), default='active')  # active, inactive, pending
    joined_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    courses = db.relationship('Course', backref='collaborator', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'email': self.user.email,
            'full_name': self.user.full_name,
            'organization': self.organization,
            'role': self.role,
            'status': self.status,
            'joined_date': self.joined_date.isoformat()
        }

class Course(db.Model):
    """Course model"""
    __tablename__ = 'courses'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    collaborator_id = db.Column(db.Integer, db.ForeignKey('collaborators.id'), nullable=False)
    category = db.Column(db.String(100), nullable=True)
    duration_hours = db.Column(db.Integer, nullable=True)
    level = db.Column(db.String(50), default='beginner')  # beginner, intermediate, advanced
    status = db.Column(db.String(50), default='draft')  # draft, published, archived
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    enrollments = db.relationship('Enrollment', backref='course', cascade='all, delete-orphan')
    verifications = db.relationship('Verification', backref='course', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'collaborator_id': self.collaborator_id,
            'category': self.category,
            'duration_hours': self.duration_hours,
            'level': self.level,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }

class Enrollment(db.Model):
    """Course Enrollment model"""
    __tablename__ = 'enrollments'
    
    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(db.Integer, db.ForeignKey('learners.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    enrollment_date = db.Column(db.DateTime, default=datetime.utcnow)
    completion_date = db.Column(db.DateTime, nullable=True)
    progress_percentage = db.Column(db.Float, default=0)
    status = db.Column(db.String(50), default='in_progress')  # in_progress, completed, dropped
    
    def to_dict(self):
        return {
            'id': self.id,
            'learner_id': self.learner_id,
            'course_id': self.course_id,
            'course_title': self.course.title,
            'enrollment_date': self.enrollment_date.isoformat(),
            'progress_percentage': self.progress_percentage,
            'status': self.status
        }

class Verification(db.Model):
    """Verification of course completion model"""
    __tablename__ = 'verifications'
    
    id = db.Column(db.Integer, primary_key=True)
    learner_id = db.Column(db.Integer, db.ForeignKey('learners.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    verifier_id = db.Column(db.Integer, db.ForeignKey('verifiers.id'), nullable=False)
    submission_date = db.Column(db.DateTime, default=datetime.utcnow)
    verification_date = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(50), default='pending')  # pending, approved, rejected
    feedback = db.Column(db.Text, nullable=True)
    score = db.Column(db.Float, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'learner_id': self.learner_id,
            'course_id': self.course_id,
            'verifier_id': self.verifier_id,
            'submission_date': self.submission_date.isoformat(),
            'status': self.status,
            'score': self.score
        }

class Opportunity(db.Model):
    """Opportunity model"""
    __tablename__ = 'opportunities'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100), nullable=True)
    required_skills = db.Column(db.JSON, default=[])
    prerequisites = db.Column(db.JSON, default=[])
    duration = db.Column(db.String(100), nullable=True)
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)
    posted_by_id = db.Column(db.Integer, db.ForeignKey('collaborators.id'), nullable=False)
    status = db.Column(db.String(50), default='open')  # open, closed, archived
    applicant_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    posted_by = db.relationship('Collaborator', backref='opportunities')
    applications = db.relationship('OpportunityApplication', backref='opportunity', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'required_skills': self.required_skills,
            'prerequisites': self.prerequisites,
            'duration': self.duration,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'applicant_count': self.applicant_count,
            'status': self.status
        }

class OpportunityApplication(db.Model):
    """Opportunity Application model"""
    __tablename__ = 'opportunity_applications'
    
    id = db.Column(db.Integer, primary_key=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey('opportunities.id'), nullable=False)
    learner_id = db.Column(db.Integer, db.ForeignKey('learners.id'), nullable=False)
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='applied')  # applied, shortlisted, rejected, accepted
    
    def to_dict(self):
        return {
            'id': self.id,
            'opportunity_id': self.opportunity_id,
            'learner_id': self.learner_id,
            'application_date': self.application_date.isoformat(),
            'status': self.status
        }

class Notification(db.Model):
    """Notification model"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=True)  # info, warning, success, error
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'type': self.notification_type,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat()
        }

class AuditLog(db.Model):
    """Audit log for tracking admin actions"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(255), nullable=False)
    entity_type = db.Column(db.String(100), nullable=True)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.JSON, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'action': self.action,
            'entity_type': self.entity_type,
            'details': self.details,
            'timestamp': self.timestamp.isoformat()
        }
