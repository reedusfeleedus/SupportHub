from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from ticket.models import Ticket, Staff, Student, CustomUser, Department
import json
from ticket.views import EmailVerificationTokenGenerator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

User = get_user_model()

class AuthenticationViewsTestCase(TestCase):
    """Test cases for authentication views"""

    def setUp(self):
        """Set up test data"""
        self.business_dept = Department.objects.create(name='Business')
        self.admin_user = User.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='adminpass123',
            role='admin'
        )
        
        self.staff_user = User.objects.create_user(
            username='staffuser',
            email='staff@example.com',
            password='staffpass123',
            role='staff'
        )
        self.staff = Staff.objects.create(user=self.staff_user, department=self.business_dept)
        
        self.student_user = User.objects.create_user(
            username='studentuser',
            email='student@example.com',
            password='studentpass123',
            role='student'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            department=self.business_dept,
            program='Computer Science',
            year_of_study=2
        )
        
        self.login_url = reverse('log_in')
        self.logout_url = reverse('logout')
        self.signup_url = reverse('sign_up')
        self.forget_password_url = reverse('forget-password')
        
        self.client = Client()

    def test_login_get(self):
        """Test login page GET request"""
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
    
    def test_login_post_success_admin(self):
        """Test successful login for admin user"""
        response = self.client.post(self.login_url, {
            'username': 'adminuser',
            'password': 'adminpass123'
        })
        
        self.assertRedirects(response, reverse('admin_dashboard'))
        
        self.assertTrue('_auth_user_id' in self.client.session)
    
    def test_login_post_success_staff(self):
        """Test successful login for staff user"""
        staff_profile = Staff.objects.get(user__username='staffuser')
        staff_profile.is_approved = True
        staff_profile.save()
        response = self.client.post(self.login_url, {
            'username': 'staffuser',
            'password': 'staffpass123'
        })
        
        self.assertRedirects(response, reverse('staff_dashboard'))
        
        self.assertTrue('_auth_user_id' in self.client.session)
    
    def test_login_post_success_student(self):
        """Test successful login for student user"""
        response = self.client.post(self.login_url, {
            'username': 'studentuser',
            'password': 'studentpass123'
        })
        
        self.assertRedirects(response, reverse('student_dashboard'))
        
        self.assertTrue('_auth_user_id' in self.client.session)
    
    def test_login_post_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = self.client.post(self.login_url, {
            'username': 'adminuser',
            'password': 'wrongpassword'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'login.html')
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Invalid username or password.")
        
        self.assertFalse('_auth_user_id' in self.client.session)
    
    def test_logout(self):
        """Test logout functionality"""
        self.client.login(username='adminuser', password='adminpass123')
        
        self.assertTrue('_auth_user_id' in self.client.session)
        
        response = self.client.get(self.logout_url)
        
        self.assertRedirects(response, self.login_url)
        
        self.assertFalse('_auth_user_id' in self.client.session)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "You have been logged out successfully.")
    
    def test_signup_get(self):
        """Test signup page GET request"""
        response = self.client.get(self.signup_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'sign_up.html')
    
    def test_signup_post_success(self):
        """Test successful user registration"""
        user_data = {
            'username': 'newuser',
            'password1': 'complex-password123',
            'password2': 'complex-password123',
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'student',
            'department': str(self.business_dept.id),
            'program': 'Computer Science',
            'year_of_study': 2
        }
        
        response = self.client.post(self.signup_url, user_data)
        
        self.assertRedirects(response, self.login_url)
        
        self.assertTrue(User.objects.filter(username='newuser').exists())
        
        new_user = User.objects.get(username='newuser')
        self.assertTrue(hasattr(new_user, 'student'))
        self.assertEqual(new_user.student.department, self.business_dept)
        self.assertEqual(new_user.student.program, 'Computer Science')
        self.assertEqual(new_user.student.year_of_study, 2)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue("Account created successfully" in str(messages[0]))
    
    def test_signup_post_validation_error(self):
        """Test signup with validation errors"""
        user_data = {
            'username': 'newuser',
            'password1': 'complex-password123',
            'password2': 'different-password', 
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'student'
        }
        
        response = self.client.post(self.signup_url, user_data)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'sign_up.html')
        
        self.assertTrue(response.context['form'].errors)
        
        self.assertFalse(User.objects.filter(username='newuser').exists())
    
    def test_verify_email(self):
        """Test email verification"""
        unverified_user = User.objects.create_user(
            username='unverified',
            email='unverified@example.com',
            password='password123',
            role='student',
            is_email_verified=False
        )
        
        token_generator = EmailVerificationTokenGenerator()
        token = token_generator.make_token(unverified_user)
        uid = urlsafe_base64_encode(force_bytes(unverified_user.pk))
        
        verify_url = reverse('verify_email', kwargs={'uidb64': uid, 'token': token})
        response = self.client.get(verify_url)
        
        self.assertRedirects(response, self.login_url)
        
        unverified_user.refresh_from_db()
        self.assertTrue(unverified_user.is_email_verified)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue("Your email has been verified successfully" in str(messages[0]))
    
    def test_verify_email_invalid_token(self):
        """Test email verification with invalid token"""
        unverified_user = User.objects.create_user(
            username='unverified',
            email='unverified@example.com',
            password='password123',
            role='student',
            is_email_verified=False
        )
        
        uid = urlsafe_base64_encode(force_bytes(unverified_user.pk))
        invalid_token = "invalid-token"
        
        verify_url = reverse('verify_email', kwargs={'uidb64': uid, 'token': invalid_token})
        response = self.client.get(verify_url)
        
        self.assertRedirects(response, self.login_url)
        
        unverified_user.refresh_from_db()
        self.assertFalse(unverified_user.is_email_verified)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "The verification link is invalid or has expired.")

class PasswordResetTestCase(TestCase):
    """Test cases for password reset flow"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            role='student'
        )
        
        self.forget_password_url = reverse('forget-password')
        self.reset_password_sent_url = reverse('email-sent')
        
        self.client = Client()
    
    def test_forget_password_get(self):
        """Test forget password page GET request"""
        response = self.client.get(self.forget_password_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forget-password/mail-page.html')
    
    def test_forget_password_post_valid_email(self):
        """Test forget password with valid email"""
        response = self.client.post(self.forget_password_url, {'email': 'test@example.com'})
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forget-password/email-sent.html')
        
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.remember_token)
    
    def test_forget_password_post_invalid_email(self):
        """Test forget password with invalid email"""
        response = self.client.post(self.forget_password_url, {'email': 'nonexistent@example.com'})
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exception/error-page.html')
    
    def test_password_reset_sent_view(self):
        """Test password reset sent view"""
        response = self.client.get(self.reset_password_sent_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forget-password/email-sent.html')
    
    def test_reset_password_view_get(self):
        """Test reset password view GET with valid token"""
        token = self.user.generate_remember_token()
        
        reset_url = reverse('forget_password_reset_password') + f'?token={token}'
        response = self.client.get(reset_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'forget-password/new-password.html')
    
    def test_reset_password_view_post_success(self):
        """Test reset password view POST success"""
        token = self.user.generate_remember_token()
        
        reset_url = reverse('forget_password_reset_password')
        response = self.client.post(reset_url, {
            'token': token,
            'new_password': 'new-password123',
            'confirm_password': 'new-password123'
        })
        
        self.assertRedirects(response, reverse('log_in'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), 'Password updated successfully.')
        
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('new-password123'))
        
        self.assertIsNone(self.user.remember_token)
    
    def test_reset_password_view_post_passwords_dont_match(self):
        """Test reset password view POST with mismatched passwords"""
        token = self.user.generate_remember_token()
        
        reset_url = reverse('forget_password_reset_password')
        response = self.client.post(reset_url, {
            'token': token,
            'new_password': 'new-password123',
            'confirm_password': 'different-password'
        })
        
        self.assertEqual(response.status_code, 302)
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), 'Passwords do not match.')
    
    def test_reset_password_view_invalid_token(self):
        """Test reset password view with invalid token"""
        reset_url = reverse('forget_password_reset_password') + '?token=invalid-token'
        response = self.client.get(reset_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'exception/error-page.html') 