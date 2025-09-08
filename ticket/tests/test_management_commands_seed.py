from django.test import TestCase
from django.core.management import call_command
from io import StringIO
from django.utils.timezone import now, timedelta
from ticket.models import CustomUser, Staff, Student, Ticket, Department
from unittest.mock import patch


class SeedCommandTest(TestCase):
    """Test the seed management command"""

    def setUp(self):
        Ticket.objects.all().delete()
        Staff.objects.all().delete()
        Student.objects.all().delete()
        CustomUser.objects.all().delete()

    def test_create_fixed_users(self):
        """Test that fixed users are created with correct roles"""
        with patch('ticket.management.commands.seed.Command.create_random_users') as mock_random_users, \
             patch('ticket.management.commands.seed.Command.create_tickets') as mock_tickets:
            mock_random_users.return_value = None
            mock_tickets.return_value = None
            
            out = StringIO()
            call_command('seed', stdout=out)
            
            self.assertEqual(CustomUser.objects.filter(username='admin_user').count(), 1)
            self.assertEqual(CustomUser.objects.filter(username='staff_user').count(), 1)
            self.assertEqual(CustomUser.objects.filter(username='student_user').count(), 1)
            
            self.assertEqual(CustomUser.objects.get(username='admin_user').role, 'admin')
            self.assertEqual(CustomUser.objects.get(username='staff_user').role, 'staff')
            self.assertEqual(CustomUser.objects.get(username='student_user').role, 'student')
            
            self.assertTrue(Staff.objects.filter(user__username='staff_user').exists())
            self.assertTrue(Student.objects.filter(user__username='student_user').exists())
            
            self.assertIn('Fixed users created', out.getvalue())

    def test_create_random_users(self):
        """Test that random users are created with correct roles"""
        with patch('ticket.management.commands.seed.Command.USER_COUNT', 5), \
             patch('ticket.management.commands.seed.Command.create_fixed_users') as mock_fixed_users, \
             patch('ticket.management.commands.seed.Command.create_tickets') as mock_tickets:
            mock_fixed_users.return_value = None
            mock_tickets.return_value = None
            
            out = StringIO()
            call_command('seed', stdout=out)
            
            self.assertEqual(CustomUser.objects.count(), 5)
            
            for user in CustomUser.objects.all():
                self.assertIn(user.role, ['staff', 'student'])
            
            staff_count = CustomUser.objects.filter(role='staff').count()
            student_count = CustomUser.objects.filter(role='student').count()
            
            self.assertEqual(Staff.objects.count(), staff_count)
            self.assertEqual(Student.objects.count(), student_count)
            
            self.assertIn('5 random users created', out.getvalue())

    def test_create_tickets(self):
        """Test that tickets are created with proper relationships"""
        test_dept = Department.objects.create(name='Test Dept Seed')
        admin_user = CustomUser.objects.create(
            username='admin_test',
            email='admin_test@example.com',
            first_name='Admin',
            last_name='Test',
            role='admin'
        )
        
        staff_user = CustomUser.objects.create(
            username='staff_test',
            email='staff_test@example.com',
            first_name='Staff',
            last_name='Test',
            role='staff'
        )
        staff = Staff.objects.create(user=staff_user, department=test_dept, role='Support Staff')
        
        student_user = CustomUser.objects.create(
            username='student_test',
            email='student_test@example.com',
            first_name='Student',
            last_name='Test',
            role='student'
        )
        student = Student.objects.create(
            user=student_user,
            department=test_dept,
            program='Computer Science',
            year_of_study=2
        )
        
        with patch('ticket.management.commands.seed.Command.TICKET_COUNT', 10), \
             patch('ticket.management.commands.seed.Command.create_fixed_users') as mock_fixed_users, \
             patch('ticket.management.commands.seed.Command.create_random_users') as mock_random_users:
            mock_fixed_users.return_value = None
            mock_random_users.return_value = None
            
            out = StringIO()
            call_command('seed', stdout=out)
            
            self.assertEqual(Ticket.objects.count(), 10)
            
            for ticket in Ticket.objects.all():
                self.assertIsNotNone(ticket.subject)
                self.assertIsNotNone(ticket.description)
                self.assertIsNotNone(ticket.status)
                self.assertIsNotNone(ticket.student)
                self.assertIsNotNone(ticket.department)
                self.assertIsNotNone(ticket.date_submitted)
                
                if ticket.status == 'closed':
                    self.assertIsNotNone(ticket.date_closed)
                
                if ticket.status in ['pending', 'closed']:
                    self.assertIsNotNone(ticket.assigned_staff)
            
            self.assertIn('10 tickets generated', out.getvalue())

    def test_full_seeding_process(self):
        """Test the full seeding process with reduced numbers"""
        with patch('ticket.management.commands.seed.Command.USER_COUNT', 3), \
             patch('ticket.management.commands.seed.Command.TICKET_COUNT', 5):
            
            out = StringIO()
            call_command('seed', stdout=out)
            
            self.assertEqual(CustomUser.objects.count(), 6)
            
            self.assertEqual(CustomUser.objects.filter(role='admin').count(), 1)
            self.assertTrue(CustomUser.objects.filter(role='staff').exists())
            self.assertTrue(CustomUser.objects.filter(role='student').exists())
            
            self.assertEqual(Staff.objects.count(), CustomUser.objects.filter(role='staff').count())
            self.assertEqual(Student.objects.count(), CustomUser.objects.filter(role='student').count())
            
            self.assertEqual(Ticket.objects.count(), 5)
            
            for ticket in Ticket.objects.all():
                self.assertIsNotNone(ticket.student)
                self.assertEqual(ticket.student.user.role, 'student')
                
            self.assertIn('Database seeding complete', out.getvalue()) 