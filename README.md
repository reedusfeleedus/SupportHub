# SupportHub

A comprehensive ticketing system built with Django that handles customer support workflows through intelligent automation. Features AI-powered response generation, smart ticket routing, and multi-channel communication to streamline support operations.

*University group project exploring modern web development practices and AI integration.*  

<img width="1708" height="755" alt="uni site" src="https://github.com/user-attachments/assets/5ba0a6d7-ec93-4d4c-b0fb-fab0af34239e" />

## Key Features

- **Smart Ticket Assignment** - Automatically routes tickets to appropriate staff based on department and workload
- **AI Response Generation** - Uses AWS Lambda to suggest contextual responses for faster resolution
- **Email-to-Ticket Conversion** - Processes departmental emails and creates trackable tickets
- **Multi-Role Dashboards** - Separate interfaces optimized for students, staff, and administrators  
- **Real-time Analytics** - Performance metrics and workload distribution insights
- **Department Management** - Isolated workflows with role-based access control

## Technical Implementation

- **Backend**: Django 5.1.2 with PostgreSQL
- **Frontend**: Bootstrap with responsive design  
- **AI Integration**: AWS Lambda for response generation
- **Email Processing**: IMAP with intelligent threading
- **Testing**: Comprehensive test suite with 95%+ coverage

## Setup

1. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run migrations:
```bash
python manage.py migrate
```

4. Seed test data (optional):
```bash
python manage.py seed
```

5. Start server:
```bash
python manage.py runserver
```

## Test Accounts

If you ran the seed command, you can login with:
- **Admin**: `admin_user` / `password123`
- **Staff**: `staff_user` / `password123`
- **Student**: `student_user` / `password123`

## Testing & Development

The project includes comprehensive testing covering:
- Automatic staff assignment algorithms
- Email-to-ticket conversion workflows  
- Role-based access control
- API endpoints and form validation

```bash
python manage.py test
```

## Project Highlights

- **Load Balancing Algorithm** - Custom implementation distributes tickets fairly across staff
- **Email Threading** - Intelligent parsing prevents duplicate ticket creation
- **AWS Integration** - Serverless AI processing with department-specific context
- **Security Design** - Role-based permissions with secure authentication flows

---
*Group project completed as part of university coursework*  
**Team**: Pranav Subash, Fahad AlAbdulrazzaq, Saleh AlSubaie, Shaikha AlYahya, Mohammed Abdullah, Ali Fakhroo, Yasir Kabir Sattar, Ricky Gordon
