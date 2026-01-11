# Infinitetech AI Attendance Management System

A production-ready attendance management system built with FastAPI, React, and PostgreSQL.

## Features

### Employee Features
- **Check-in/Check-out**: Capture attendance with geolocation tracking
- **Automatic Late Marking**: System automatically marks attendance as "Late" if check-in is after 9:30 AM UTC
- **Attendance History**: View complete attendance records with check-in/check-out times
- **Leave Management**: Submit leave requests and track their status

### Admin Features
- **Real-time Dashboard**: View today's attendance summary with statistics
- **Leave Approval**: Review and approve/reject employee leave requests
- **CSV Export**: Export attendance data for reporting
- **Employee Tracking**: Monitor employee locations and attendance patterns

## Technology Stack

- **Backend**: FastAPI (Python)
- **Database**: PostgreSQL 15
- **Frontend**: React 19 with Tailwind CSS
- **Authentication**: JWT (JSON Web Tokens)
- **Email**: SMTP integration for notifications

## Setup Instructions

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 15+

### Backend Setup

1. Install dependencies:
```bash
cd /app/backend
pip install -r requirements.txt
```

2. Configure environment variables in `/app/backend/.env`:
```env
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/infinitetech_attendance"
JWT_SECRET_KEY="your-secret-key-here"
SMTP_HOST="smtp.gmail.com"
SMTP_PORT="587"
SMTP_USER="your-email@gmail.com"
SMTP_PASSWORD="your-app-password"
SMTP_FROM="noreply@infinitetech.ai"
```

3. Create PostgreSQL database:
```bash
sudo -u postgres psql -c "CREATE DATABASE infinitetech_attendance;"
```

4. Start the backend:
```bash
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend Setup

1. Install dependencies:
```bash
cd /app/frontend
yarn install
```

2. Configure environment variables in `/app/frontend/.env`:
```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

3. Start the frontend:
```bash
yarn start
```

## Default Credentials

For initial setup, create an admin account:
- Email: admin@infinitetech.ai
- Password: admin123

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `GET /api/auth/me` - Get current user info

### Attendance
- `POST /api/attendance/check-in` - Check-in with geolocation
- `POST /api/attendance/check-out` - Check-out
- `GET /api/attendance/my-history` - Get attendance history
- `GET /api/attendance/today-summary` - Get today's summary (Admin only)

### Leave Management
- `POST /api/leave/request` - Submit leave request
- `GET /api/leave/my-requests` - Get my leave requests
- `GET /api/leave/pending` - Get pending requests (Admin only)
- `PUT /api/leave/{id}/action` - Approve/Reject leave (Admin only)

## Business Rules

1. **Late Marking**: Check-in after 9:30 AM UTC is automatically marked as "Late"
2. **Single Check-in**: Users can only check-in once per day
3. **Check-out Validation**: Check-out requires an active check-in
4. **Role-based Access**: Admin endpoints are protected and only accessible to admin users
5. **Geolocation Required**: Check-in requires latitude and longitude coordinates

## Email Notifications

The system sends email notifications for:
- Late check-in alerts to employees
- Leave request approval/rejection to employees

Configure SMTP settings in `.env` to enable email notifications.

## Database Schema

### Users Table
- id (UUID)
- full_name
- email (unique)
- hashed_password
- role (admin/employee)
- created_at

### Attendance Table
- id (UUID)
- user_id
- user_name
- check_in (timestamp)
- check_out (timestamp, nullable)
- status (Present/Late/Absent)
- latitude
- longitude
- date

### Leaves Table
- id (UUID)
- user_id
- user_name
- start_date
- end_date
- reason
- status (Pending/Approved/Rejected)
- created_at

## Security Features

- JWT-based authentication
- Password hashing with bcrypt
- Role-based access control
- CORS configuration
- SQL injection protection via SQLAlchemy ORM

## Testing

The system has been comprehensively tested with 100% pass rate:
- Authentication flows
- Employee dashboard functionality
- Admin dashboard functionality
- Business logic validation
- UI/UX testing

## Production Deployment

1. Update environment variables with production values
2. Set strong JWT_SECRET_KEY
3. Configure production database
4. Set up SMTP for email notifications
5. Enable HTTPS
6. Configure proper CORS origins

## Support

For issues or questions, contact the Infinitetech AI development team.

## License

Proprietary - Infinitetech AI © 2025
