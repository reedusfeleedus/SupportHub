import datetime
from django.test import TestCase, RequestFactory
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.urls import reverse
from ticket.models import Ticket, Staff, Student, AdminMessage, StudentMessage, StaffMessage, CustomUser, Department


class AnalyticsCalculationsTest(TestCase):
    """Tests for the analytics calculation logic."""
    
    def setUp(self):
        """Set up test data with very specific timing for predictable calculations."""
        self.business_dept = Department.objects.create(name='Business')
        self.law_dept = Department.objects.create(name='Law')
        self.admin_user = CustomUser.objects.create_user(
            username='admin_calc',
            email='admin_calc@university.edu',
            password='adminpassword',
            role='admin',
            first_name='Admin',
            last_name='Calculator'
        )
        
        self.staff_user = CustomUser.objects.create_user(
            username='staff_calc',
            email='staff_calc@university.edu',
            password='staffpassword',
            role='staff',
            first_name='Staff',
            last_name='Calculator'
        )
        self.staff = Staff.objects.create(
            user=self.staff_user,
            department=self.business_dept,
            role='IT Support'
        )
        
        self.student_user = CustomUser.objects.create_user(
            username='student_calc',
            email='student_calc@university.edu',
            password='studentpassword',
            role='student',
            first_name='Student',
            last_name='Calculator'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            department=self.business_dept,
            program='MBA',
            year_of_study=2
        )
        
        self.base_time = timezone.now().replace(microsecond=0)
        
        submission_time1 = self.base_time - datetime.timedelta(days=7)
        close_time1 = submission_time1 + datetime.timedelta(hours=10)
        
        self.ticket1 = Ticket.objects.create(
            subject='Calculation Test Ticket 1',
            description='This is a test ticket with 10 hour resolution time',
            status='closed',
            student=self.student,
            assigned_staff=self.staff,
            closed_by=self.staff,
            department=self.business_dept,
            priority='normal',
            date_submitted=submission_time1,
            date_closed=close_time1,
            rating=5
        )
        
        response_time1 = submission_time1 + datetime.timedelta(hours=2)
        
        AdminMessage.objects.create(
            ticket=self.ticket1,
            author=self.student_user,
            content='Initial message from student',
            created_at=submission_time1
        )
        
        AdminMessage.objects.create(
            ticket=self.ticket1,
            author=self.staff_user,
            content='Response from staff after 2 hours',
            created_at=response_time1
        )
        
        submission_time2 = self.base_time - datetime.timedelta(days=5)
        close_time2 = submission_time2 + datetime.timedelta(hours=20)
        
        self.ticket2 = Ticket.objects.create(
            subject='Calculation Test Ticket 2',
            description='This is a test ticket with 20 hour resolution time',
            status='closed',
            student=self.student,
            assigned_staff=self.staff,
            closed_by=self.staff,
            department=self.business_dept,
            priority='urgent',
            date_submitted=submission_time2,
            date_closed=close_time2,
            rating=4
        )
        
        response_time2 = submission_time2 + datetime.timedelta(hours=4)
        
        AdminMessage.objects.create(
            ticket=self.ticket2,
            author=self.student_user,
            content='Initial message from student',
            created_at=submission_time2
        )
        
        AdminMessage.objects.create(
            ticket=self.ticket2,
            author=self.staff_user,
            content='Response from staff after 4 hours',
            created_at=response_time2
        )
        
        self.factory = RequestFactory()
        
        self.client.login(username='admin_calc', password='adminpassword')
    
    def test_resolution_time_calculation(self):
        """Test that resolution time is calculated correctly."""
        response = self.client.get(reverse('admin_analytics'))
        
        self.assertEqual(response.status_code, 200)
        
        analytics = response.context['analytics']
        
        self.assertAlmostEqual(analytics['avg_resolution_time'], 15.0, delta=0.1)
    
    def test_response_time_calculation(self):
        """Test that average response time is calculated correctly."""
        response = self.client.get(reverse('admin_analytics'))
        
        self.assertEqual(response.status_code, 200)
        
        analytics = response.context['analytics']
        
        self.assertAlmostEqual(analytics['avg_response_time'], 3.0, delta=0.1)
    
    def test_negative_resolution_time_prevention(self):
        """Test that negative resolution times are prevented."""
        bad_ticket = Ticket.objects.create(
            subject='Bad Date Ticket',
            description='This ticket has incorrect dates',
            status='closed',
            student=self.student,
            assigned_staff=self.staff,
            department=self.business_dept,
            priority='normal',
            date_submitted=self.base_time,
            date_closed=self.base_time - datetime.timedelta(hours=5), 
            rating=3
        )
                
        response = self.client.get(reverse('admin_analytics'))
        
        self.assertEqual(response.status_code, 200)
        
        analytics = response.context['analytics']
        
        self.assertGreaterEqual(analytics['avg_resolution_time'], 0)
        
        bad_ticket.delete()
    
    def test_department_distribution(self):
        """Test that department distribution is calculated correctly."""
        Ticket.objects.create(
            subject='Law Department Ticket',
            description='This is a test ticket from the law department',
            status='open',
            student=self.student, 
            department=self.law_dept,
            priority='normal',
            date_submitted=self.base_time - datetime.timedelta(days=1)
        )
        
        response = self.client.get(reverse('admin_analytics'))
        
        self.assertEqual(response.status_code, 200)
        
        analytics = response.context['analytics']
        
        dept_counts = {item['name']: item['count'] for item in analytics['department_counts']}
        
        self.assertEqual(dept_counts.get('Business'), 2)
        self.assertEqual(dept_counts.get('Law'), 1)


class TicketExpirationTest(TestCase):
    """Test the ticket expiration functionality."""
    
    def setUp(self):
        """Set up test data for expiration testing."""
        self.business_dept = Department.objects.create(name='Business')
        self.student_user = CustomUser.objects.create_user(
            username='expiration_student',
            email='expiration@university.edu',
            password='password',
            role='student',
            first_name='Expiration',
            last_name='Test'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            department=self.business_dept,
            program='MBA',
            year_of_study=2
        )
        
        self.now = timezone.now()
        past_date = self.now - datetime.timedelta(days=1)
        
        self.expired_ticket = Ticket.objects.create(
            subject='Expired Ticket',
            description='This is an expired ticket',
            status='open',
            student=self.student,
            department=self.business_dept,
            priority='normal',
            date_submitted=self.now - datetime.timedelta(days=31),  
            expiration_date=past_date  
        )
    
    