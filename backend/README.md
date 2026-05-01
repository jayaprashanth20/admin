# Admin Portal Backend

A comprehensive Flask-based REST API backend for the Admin Portal application. Built with PostgreSQL, SQLAlchemy ORM, and JWT authentication.

## Features

- **Authentication**: User registration, login, password reset with JWT tokens
- **Learner Management**: Create, update, delete learners; track progress and enrollments
- **Verifier Management**: Manage course verifiers with specializations and approval rates
- **Collaborator Management**: Handle content creators with course management
- **Course Management**: Create and manage courses with enrollments
- **Opportunity Management**: Post and track opportunities with applications
- **Analytics & Reports**: Comprehensive dashboard stats, activity charts, and detailed reports
- **CORS Enabled**: Ready for frontend integration
- **Render Ready**: Configured for easy deployment on Render

## Project Structure

```
backend/
├── app.py                 # Main Flask application
├── config.py             # Configuration management
├── database.py           # Database initialization
├── models.py             # SQLAlchemy ORM models
├── utils.py              # Helper functions and decorators
├── routes/               # API route blueprints
│   ├── auth.py           # Authentication endpoints
│   ├── dashboard.py      # Dashboard analytics
│   ├── learners.py       # Learner management
│   ├── verifiers.py      # Verifier management
│   ├── collaborators.py  # Collaborator management
│   ├── opportunities.py  # Opportunity management
│   └── reports.py        # Reports and analytics
├── wsgi.py               # WSGI entry point for production
├── requirements.txt      # Python dependencies
├── Procfile              # Process file for Render
├── render.yaml           # Render deployment config
├── .env                  # Environment variables
└── README.md            # This file
```

## Installation

### Prerequisites
- Python 3.8+
- PostgreSQL database
- pip or conda

### Local Setup

1. **Clone the repository**
```bash
cd backend
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
Create `.env` file in the backend directory:
```env
FLASK_ENV=development
FLASK_APP=app.py
DATABASE_URL=postgresql://postgres:1234@localhost:5432/student_data
SECRET_KEY=your-secret-key-change-in-production
JWT_SECRET_KEY=jwt-secret-key-change-in-production
```

5. **Initialize database**
```bash
flask db upgrade
# Or for first time setup
python -c "from app import create_app; app = create_app(); app.app_context().push()"
```

6. **Run the development server**
```bash
python app.py
```

The API will be available at `http://localhost:5000`

## API Endpoints

### Authentication
- `POST /api/auth/signup` - Register new user
- `POST /api/auth/login` - User login
- `POST /api/auth/forgot-password` - Forgot password
- `POST /api/auth/reset-password` - Reset password
- `POST /api/auth/verify-email` - Verify email
- `POST /api/auth/resend-verification` - Resend verification code

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics
- `GET /api/dashboard/activity-chart` - Activity chart data
- `GET /api/dashboard/top-courses` - Top performing courses
- `GET /api/dashboard/pending-tasks` - Pending tasks
- `GET /api/dashboard/recent-activity` - Recent activity logs
- `GET /api/dashboard/course-distribution` - Course distribution

### Learners
- `GET /api/learners` - List all learners (with filtering)
- `GET /api/learners/<id>` - Get learner details
- `POST /api/learners` - Create learner
- `PUT /api/learners/<id>` - Update learner
- `DELETE /api/learners/<id>` - Delete learner
- `POST /api/learners/bulk-upload` - Bulk upload learners (CSV)
- `GET /api/learners/stats` - Learner statistics
- `GET /api/learners/<id>/enrollments` - Get learner enrollments
- `PUT /api/learners/<id>/progress` - Update progress

### Verifiers
- `GET /api/verifiers` - List all verifiers
- `GET /api/verifiers/<id>` - Get verifier details
- `POST /api/verifiers` - Create verifier
- `PUT /api/verifiers/<id>` - Update verifier
- `DELETE /api/verifiers/<id>` - Delete verifier
- `POST /api/verifiers/bulk-upload` - Bulk upload verifiers
- `GET /api/verifiers/stats` - Verifier statistics
- `POST /api/verifiers/<id>/approve/<verification_id>` - Approve verification
- `POST /api/verifiers/<id>/reject/<verification_id>` - Reject verification

### Collaborators
- `GET /api/collaborators` - List all collaborators
- `GET /api/collaborators/<id>` - Get collaborator details
- `POST /api/collaborators` - Create collaborator
- `PUT /api/collaborators/<id>` - Update collaborator
- `DELETE /api/collaborators/<id>` - Delete collaborator
- `GET /api/collaborators/<id>/courses` - Get collaborator courses
- `POST /api/collaborators/<id>/approve` - Approve collaborator
- `POST /api/collaborators/<id>/reject` - Reject collaborator
- `GET /api/collaborators/stats` - Collaborator statistics

### Opportunities
- `GET /api/opportunities` - List opportunities
- `GET /api/opportunities/<id>` - Get opportunity details
- `POST /api/opportunities` - Create opportunity
- `PUT /api/opportunities/<id>` - Update opportunity
- `DELETE /api/opportunities/<id>` - Delete opportunity
- `GET /api/opportunities/<id>/applications` - Get applications
- `POST /api/opportunities/<id>/apply` - Apply to opportunity
- `POST /api/opportunities/applications/<id>/approve` - Approve application
- `POST /api/opportunities/applications/<id>/reject` - Reject application
- `GET /api/opportunities/stats` - Opportunity statistics

### Reports
- `GET /api/reports/enrollment-report` - Enrollment report
- `GET /api/reports/learner-progress-report` - Learner progress report
- `GET /api/reports/course-performance-report` - Course performance report
- `GET /api/reports/verification-report` - Verification report
- `GET /api/reports/opportunity-report` - Opportunity report
- `GET /api/reports/user-activity-report` - User activity report
- `GET /api/reports/summary-report` - Summary report
- `GET /api/reports/export` - Export report

## Database Models

### User
- Base user model with authentication
- Roles: admin, learner, verifier, collaborator

### Learner
- Student profile with progress tracking
- Enrollment history

### Verifier
- Course verifier/assessor profile
- Specializations and approval rates

### Collaborator
- Content creator profile
- Organization and role information

### Course
- Course offerings from collaborators
- Multiple status states (draft, published, archived)

### Enrollment
- Student course enrollments
- Progress tracking

### Verification
- Course completion verification
- Submission and approval workflow

### Opportunity
- Job/project opportunities
- Skills and prerequisites

### OpportunityApplication
- Learner applications to opportunities

### Notification
- System notifications for users

### AuditLog
- Admin action tracking

## Deployment on Render

### Prerequisites
- Render account
- PostgreSQL database (can use Render's managed database)
- GitHub repository

### Steps

1. **Connect GitHub Repository**
   - Push your code to GitHub
   - Go to Render.com and click "New +" → "Web Service"
   - Connect your GitHub repository

2. **Configure Web Service**
   - Name: `admin-backend`
   - Environment: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn wsgi:app`
   - Plan: Free (or Starter)

3. **Set Environment Variables**
   Add in Environment settings:
   ```
   FLASK_ENV=production
   DATABASE_URL=postgresql://user:password@host:5432/student_data
   SECRET_KEY=<generate-random-key>
   JWT_SECRET_KEY=<generate-random-key>
   ```

4. **Create Database**
   - In Render, create a managed PostgreSQL database
   - Get the database URL and update `DATABASE_URL` environment variable

5. **Deploy**
   - Click "Create Web Service"
   - Render will automatically deploy on every push to main/master branch

### Database Migration on Render

After first deployment:
```bash
# SSH into Render service
python -c "from app import create_app; app = create_app('production'); app.app_context().push()"
```

## Authentication

All protected endpoints require JWT token in Authorization header:
```
Authorization: Bearer <token>
```

Default credentials for testing:
- Email: admin@example.com
- Password: Admin123!@

## Error Handling

All endpoints return standardized JSON responses:

**Success Response:**
```json
{
  "success": true,
  "message": "Operation successful",
  "data": { /* response data */ }
}
```

**Error Response:**
```json
{
  "success": false,
  "message": "Error description",
  "data": null
}
```

## CORS Configuration

CORS is enabled for:
- `http://localhost:3000` (React dev)
- `http://localhost:5000` (Flask dev)
- All HTTPS domains

## Development

### Running Tests
```bash
pytest
```

### Database Migrations
```bash
# Create migration
flask db migrate -m "Description"

# Apply migration
flask db upgrade

# Revert migration
flask db downgrade
```

### Code Style
The project follows PEP 8 style guide.

## Troubleshooting

### Database Connection Error
- Ensure PostgreSQL is running
- Check DATABASE_URL is correct
- Verify psycopg2 is installed

### CORS Issues
- Check frontend origin is in CORS_ORIGINS
- Ensure Authorization header is properly formatted

### JWT Token Issues
- Verify JWT_SECRET_KEY matches on both requests and responses
- Check token expiration (24 hours default)

## Future Enhancements

- [ ] Email notifications
- [ ] SMS notifications
- [ ] Advanced analytics with charts
- [ ] Batch operations API
- [ ] File upload (course materials)
- [ ] Payment integration
- [ ] User roles and permissions system
- [ ] Activity logging and audit trails
- [ ] Search functionality enhancement
- [ ] API rate limiting

## License

Proprietary - All rights reserved

## Support

For support, contact the development team.
