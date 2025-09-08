import datetime
from unittest.mock import patch
from io import StringIO
import csv

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from ticket.models import Ticket, Staff, Student, AdminMessage, StudentMessage, StaffMessage, CustomUser, Department


class AnalyticsViewsTest(TestCase):
    """Tests for the analytics dashboard and export views."""
    
    def setUp(self):
        """Set up test data."""
        self.business_dept = Department.objects.create(name='Business')
        self.arts_dept = Department.objects.create(name='Arts & Humanities')
        self.law_dept = Department.objects.create(name='Law')
        self.admin_user = CustomUser.objects.create_user(
            username='admin_user',
            email='admin@university.edu',
            password='adminpassword',
            role='admin',
            first_name='Admin',
            last_name='User'
        )
        
        self.staff_user = CustomUser.objects.create_user(
            username='staff_user',
            email='staff@university.edu',
            password='staffpassword',
            role='staff',
            first_name='Staff',
            last_name='User'
        )
        self.staff = Staff.objects.create(
            user=self.staff_user,
            department=self.business_dept,
            role='IT Support'
        )
        
        self.student_user = CustomUser.objects.create_user(
            username='student_user',
            email='student@university.edu',
            password='studentpassword',
            role='student',
            first_name='Student',
            last_name='User'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            department=self.business_dept,
            program='MBA',
            year_of_study=2
        )
        
        self.now = timezone.now()
        self.one_day_ago = self.now - datetime.timedelta(days=1)
        self.two_days_ago = self.now - datetime.timedelta(days=2)
        self.five_days_ago = self.now - datetime.timedelta(days=5)
        
        self.open_ticket = Ticket.objects.create(
            subject='Open Test Ticket',
            description='This is an open test ticket',
            status='open',
            student=self.student,
            department=self.business_dept,
            priority='normal',
            date_submitted=self.two_days_ago
        )
        
        self.pending_ticket = Ticket.objects.create(
            subject='Pending Test Ticket',
            description='This is a pending test ticket',
            status='pending',
            student=self.student,
            assigned_staff=self.staff,
            department=self.arts_dept,
            priority='urgent',
            date_submitted=self.five_days_ago
        )
        
        self.closed_ticket = Ticket.objects.create(
            subject='Closed Test Ticket',
            description='This is a closed test ticket',
            status='closed',
            student=self.student,
            assigned_staff=self.staff,
            closed_by=self.staff,
            department=self.law_dept,
            priority='low',
            date_submitted=self.five_days_ago,
            date_closed=self.one_day_ago,
            rating=4
        )
        
        AdminMessage.objects.create(
            ticket=self.open_ticket,
            author=self.student_user,
            content='Initial message from student',
            created_at=self.open_ticket.date_submitted
        )
        
        AdminMessage.objects.create(
            ticket=self.pending_ticket,
            author=self.student_user,
            content='Initial message from student',
            created_at=self.pending_ticket.date_submitted
        )
        
        AdminMessage.objects.create(
            ticket=self.pending_ticket,
            author=self.staff_user,
            content='Response from staff',
            created_at=self.pending_ticket.date_submitted + datetime.timedelta(hours=4)
        )
        
        AdminMessage.objects.create(
            ticket=self.closed_ticket,
            author=self.student_user,
            content='Initial message from student',
            created_at=self.closed_ticket.date_submitted
        )
        
        AdminMessage.objects.create(
            ticket=self.closed_ticket,
            author=self.staff_user,
            content='Response from staff',
            created_at=self.closed_ticket.date_submitted + datetime.timedelta(hours=2)
        )
        
        self.client = Client()
        self.client.login(username='admin_user', password='adminpassword')
    
    def test_analytics_dashboard_access(self):
        """Test that the analytics dashboard can be accessed by admin."""
        response = self.client.get(reverse('admin_analytics'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'admin-panel/admin_analytics.html')
    
    def test_analytics_dashboard_denied_for_non_admin(self):
        """Test that non-admin users cannot access the analytics dashboard."""
        self.client.logout()
        self.client.login(username='staff_user', password='staffpassword')
        
        response = self.client.get(reverse('admin_analytics'))
        self.assertEqual(response.status_code, 403)
    
    def test_analytics_dashboard_data(self):
        """Test that the analytics dashboard contains the correct data."""
        response = self.client.get(reverse('admin_analytics'))
        
        analytics = response.context['analytics']
        Ticket.objects.create(
        subject='Additional Business Ticket',
        description='This is another business department ticket',
        status='open',
        student=self.student,
        department=self.business_dept,
        priority='normal',
        date_submitted=timezone.now() - datetime.timedelta(days=1)
    )
        self.assertEqual(analytics['total_tickets'], 3)
        self.assertEqual(analytics['open_tickets'], 1)
        self.assertEqual(analytics['pending_tickets'], 1)
        self.assertEqual(analytics['closed_tickets'], 1)
        
        self.assertEqual(analytics['status_counts']['open'], 1)
        self.assertEqual(analytics['status_counts']['pending'], 1)
        self.assertEqual(analytics['status_counts']['closed'], 1)
        
        self.assertAlmostEqual(analytics['resolution_rate'], 33.3, delta=0.1)
        
        dept_counts = {item['name']: item['count'] for item in analytics['department_counts']}
        self.assertEqual(dept_counts.get('Business'), 1)  
        self.assertEqual(dept_counts.get('Law'), 1)  
        
        self.assertTrue(len(analytics['staff_performance']) > 0)
        
        self.assertGreaterEqual(analytics['avg_resolution_time'], 0)
    
    def test_export_tickets_csv(self):
        """Test the export tickets CSV functionality."""
        response = self.client.get(reverse('export_tickets_csv'))
        
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertTrue('attachment; filename=' in response['Content-Disposition'])
        
        content = response.content.decode('utf-8')
        reader = csv.reader(StringIO(content))
        rows = list(reader)
        
        self.assertEqual(len(rows), 4)  
        self.assertTrue('Ticket ID' in rows[0])
        self.assertTrue('Subject' in rows[0])
        self.assertTrue('Status' in rows[0])
        
        ticket_subjects = [row[1] for row in rows[1:]]  
        self.assertIn('Open Test Ticket', ticket_subjects)
        self.assertIn('Pending Test Ticket', ticket_subjects)
        self.assertIn('Closed Test Ticket', ticket_subjects)
    
    def test_export_performance_csv(self):
        """Test the export performance CSV functionality."""
        response = self.client.get(reverse('export_performance_csv'))
        
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertTrue('attachment; filename=' in response['Content-Disposition'])
        
        content = response.content.decode('utf-8')
        reader = csv.reader(StringIO(content))
        rows = list(reader)
        
        self.assertTrue(len(rows) >= 2)  
        self.assertTrue('Staff Name' in rows[0])
        self.assertTrue('Department' in rows[0])
        self.assertTrue('Total Tickets' in rows[0])
        
        staff_names = [row[0] for row in rows[1:]]
        self.assertIn('Staff User', staff_names)
    
    def test_date_filtering(self):
        """Test that date filtering works correctly."""
        today = timezone.now().date()
        yesterday = today - datetime.timedelta(days=1)
        
        url = reverse('admin_analytics') + f'?date_from={yesterday}&date_to={today}'
        response = self.client.get(url)
        
        analytics = response.context['analytics']
        
   
        self.assertTrue(analytics['total_tickets'] > 0)
    
    def test_avg_response_time_calculation(self):
        """Test that average response time is calculated correctly."""
        response = self.client.get(reverse('admin_analytics'))
        analytics = response.context['analytics']
       
        self.assertGreaterEqual(analytics['avg_response_time'], 0)
        self.assertLessEqual(analytics['avg_response_time'], 24)  