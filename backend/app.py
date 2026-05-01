import os
from flask import Flask, jsonify
from flask_cors import CORS
from config import config
from database import init_db, db, migrate

# Import blueprints
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.learners import learner_bp
from routes.verifiers import verifier_bp
from routes.collaborators import collaborator_bp
from routes.opportunities import opportunity_bp
from routes.reports import reports_bp

def create_app(config_name=None):
    """Create and configure Flask application"""
    
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://localhost:5000", "https://*"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Initialize database
    init_db(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(learner_bp)
    app.register_blueprint(verifier_bp)
    app.register_blueprint(collaborator_bp)
    app.register_blueprint(opportunity_bp)
    app.register_blueprint(reports_bp)
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'message': 'Backend is running'
        }), 200
    
    # 404 handler
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'message': 'Endpoint not found'
        }), 404
    
    # 500 handler
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'Internal server error'
        }), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
for rule in app.url_map.iter_rules():
    print(rule)