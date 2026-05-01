# Render Deployment Guide

This guide walks you through deploying the Admin Portal Backend on Render.

## Prerequisites

1. **Render Account**: Create a free account at https://render.com
2. **GitHub Repository**: Push your code to GitHub
3. **PostgreSQL Database**: Render provides managed PostgreSQL

## Step-by-Step Deployment

### 1. Create PostgreSQL Database on Render

1. Go to Render Dashboard
2. Click "New +" → "PostgreSQL"
3. Configure:
   - Name: `student-data-db`
   - Region: Choose closest to you
   - PostgreSQL Version: Latest
4. Click "Create Database"
5. Note the Internal Database URL

### 2. Deploy Web Service

1. Go to Render Dashboard
2. Click "New +" → "Web Service"
3. Connect your GitHub account if not already connected
4. Select the repository with the backend code
5. Configure:
   - Name: `admin-backend`
   - Region: Same as database
   - Branch: `main` or `master`
   - Runtime: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn wsgi:app`
   - Plan: **Free** (or Starter if free is unavailable)

### 3. Add Environment Variables

1. In the Web Service settings, scroll to "Environment"
2. Add the following environment variables:

```
FLASK_ENV=production
DATABASE_URL=postgresql://[user]:[password]@[host]:[port]/[dbname]
SECRET_KEY=[generate a random string]
JWT_SECRET_KEY=[generate a random string]
```

Replace `[user]`, `[password]`, `[host]`, `[port]`, and `[dbname]` with values from your PostgreSQL database URL.

To generate random keys, use:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

3. Click "Save Changes"

### 4. Deploy

1. Render will automatically start deployment when you save environment variables
2. Check deployment logs in the "Events" tab
3. Once deployed, you'll get a URL like: `https://admin-backend-xxx.onrender.com`

### 5. Verify Deployment

Test the health check endpoint:
```bash
curl https://admin-backend-xxx.onrender.com/api/health
```

Expected response:
```json
{
  "status": "healthy",
  "message": "Backend is running"
}
```

### 6. Initialize Database (First Time Only)

After first deployment, you need to initialize the database:

1. Option A - Using Render Shell:
   - Go to Web Service → Shell (if available)
   - Run database initialization commands

2. Option B - Using Python:
```python
from app import create_app, db
app = create_app('production')
with app.app_context():
    db.create_all()
```

## Configuration

### Database Connection

Your DATABASE_URL should follow this format:
```
postgresql://username:password@host:port/database_name
```

Render provides the Internal Database URL which looks like:
```
postgresql://admin:xxxxx@dpg-xxxxx.postgres.render.com/studentdb
```

### Automatic Deployments

Every push to your main/master branch will trigger automatic deployment.

To disable auto-deploy:
1. Go to Web Service Settings
2. Uncheck "Auto-Deploy"

## Monitoring

### View Logs
- Go to Web Service → Logs tab
- Real-time logs show API requests and errors

### View Metrics
- Go to Web Service → Metrics tab
- Monitor CPU, Memory, and Network usage

### Alerts
- Go to Web Service → Settings → Notifications
- Set up email alerts for deployment failures

## Troubleshooting

### Build Fails
- Check requirements.txt for compatibility
- Ensure all dependencies are listed
- Check build logs for specific errors

### Database Connection Error
- Verify DATABASE_URL environment variable
- Ensure PostgreSQL database is running
- Check firewall/network settings

### Blank Page / 502 Error
- Check application logs
- Ensure FLASK_ENV is set to 'production'
- Verify SECRET_KEY and JWT_SECRET_KEY are set

### Database Migrations

If migrations are needed:

1. Add migration files to version control:
```bash
flask db migrate -m "Initial migration"
flask db upgrade
git add migrations/
git commit -m "Add database migrations"
git push
```

2. In Render Shell or build script, run:
```bash
flask db upgrade
```

## Performance Optimization

### For Better Performance:
1. Use Starter plan instead of Free
2. Choose a database region close to users
3. Enable caching for static data
4. Use connection pooling for database

### Cost Estimation:
- Free Web Service: $0 (limited to 0.5 CPU, shared memory)
- PostgreSQL Database: $7/month (1GB storage)
- Starter Plan: $7/month for Web Service

## Custom Domain

1. In Web Service Settings, find "Custom Domain"
2. Enter your domain (e.g., api.example.com)
3. Follow DNS configuration instructions
4. Render will provide SSL certificate automatically

## Scaling

For production use:
1. Upgrade to Starter or Pro plan
2. Enable auto-scaling if needed
3. Increase database resources
4. Consider using Render's Redis for caching

## Backup Strategy

### Database Backup:
1. Render automatically backs up PostgreSQL daily
2. Retention: 7 days for free tier
3. To restore: Contact Render support

### Code Backup:
- Keep repository updated on GitHub
- Regularly commit and push changes

## Security Best Practices

1. **Change default credentials**:
   - Update SECRET_KEY and JWT_SECRET_KEY in production
   - Use strong, random values

2. **CORS Configuration**:
   - Update CORS origins to match your frontend domain
   - Remove localhost from production

3. **Database Security**:
   - Use strong passwords
   - Restrict database access to web service only
   - Enable SSL for database connections

4. **Environment Variables**:
   - Never commit `.env` file
   - Use Render's environment variables
   - Rotate secrets periodically

## Updating the Application

1. Make changes to your code
2. Commit and push to GitHub
3. Render automatically deploys (if auto-deploy enabled)
4. Check deployment status in Events tab

## Support

For Render-specific issues:
- Documentation: https://render.com/docs
- Support: https://support.render.com
- Status: https://status.render.com

## Additional Resources

- Flask Documentation: https://flask.palletsprojects.com/
- SQLAlchemy: https://www.sqlalchemy.org/
- PostgreSQL: https://www.postgresql.org/docs/
- Gunicorn: https://gunicorn.org/
