import requests
import sys
import json
from datetime import datetime, timezone
import time

class InfinitechAttendanceAPITester:
    def __init__(self, base_url="https://ai-timekeeper-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.admin_token = None
        self.employee_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "name": name,
            "success": success,
            "details": details
        })

    def make_request(self, method, endpoint, data=None, token=None, expected_status=200):
        """Make HTTP request with proper headers"""
        url = f"{self.base_url}/api/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=30)
            
            success = response.status_code == expected_status
            return success, response.status_code, response.json() if response.content else {}
            
        except requests.exceptions.RequestException as e:
            return False, 0, {"error": str(e)}
        except json.JSONDecodeError:
            return False, response.status_code, {"error": "Invalid JSON response"}

    def test_admin_login(self):
        """Test admin login"""
        success, status, response = self.make_request(
            'POST', 
            'auth/login',
            data={"email": "admin@infinitetech.ai", "password": "admin123"}
        )
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            self.log_test("Admin Login", True)
            return True
        else:
            self.log_test("Admin Login", False, f"Status: {status}, Response: {response}")
            return False

    def test_employee_login(self):
        """Test employee login"""
        success, status, response = self.make_request(
            'POST',
            'auth/login', 
            data={"email": "john@infinitetech.ai", "password": "john123"}
        )
        
        if success and 'access_token' in response:
            self.employee_token = response['access_token']
            self.log_test("Employee Login", True)
            return True
        else:
            self.log_test("Employee Login", False, f"Status: {status}, Response: {response}")
            return False

    def test_invalid_login(self):
        """Test invalid login credentials"""
        success, status, response = self.make_request(
            'POST',
            'auth/login',
            data={"email": "invalid@test.com", "password": "wrongpass"},
            expected_status=401
        )
        
        self.log_test("Invalid Login (Should Fail)", success, f"Status: {status}")

    def test_employee_registration(self):
        """Test new employee registration"""
        test_email = f"test_employee_{int(time.time())}@infinitetech.ai"
        success, status, response = self.make_request(
            'POST',
            'auth/register',
            data={
                "full_name": "Test Employee",
                "email": test_email,
                "password": "testpass123",
                "role": "employee"
            }
        )
        
        self.log_test("Employee Registration", success, f"Status: {status}, Response: {response}")

    def test_get_current_user_admin(self):
        """Test get current user for admin"""
        if not self.admin_token:
            self.log_test("Get Current User (Admin)", False, "No admin token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'auth/me',
            token=self.admin_token
        )
        
        valid_response = success and response.get('role') == 'admin'
        self.log_test("Get Current User (Admin)", valid_response, f"Status: {status}, Role: {response.get('role', 'N/A')}")

    def test_get_current_user_employee(self):
        """Test get current user for employee"""
        if not self.employee_token:
            self.log_test("Get Current User (Employee)", False, "No employee token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'auth/me',
            token=self.employee_token
        )
        
        valid_response = success and response.get('role') == 'employee'
        self.log_test("Get Current User (Employee)", valid_response, f"Status: {status}, Role: {response.get('role', 'N/A')}")

    def test_employee_check_in(self):
        """Test employee check-in"""
        if not self.employee_token:
            self.log_test("Employee Check-in", False, "No employee token available")
            return False
            
        success, status, response = self.make_request(
            'POST',
            'attendance/check-in',
            data={"latitude": 40.7128, "longitude": -74.0060},
            token=self.employee_token
        )
        
        # Check if already checked in today (expected behavior)
        if status == 400 and "Already checked in today" in str(response):
            self.log_test("Employee Check-in", True, "Already checked in today (expected)")
            return True
        elif success:
            self.log_test("Employee Check-in", True, f"Status: {response.get('status', 'N/A')}")
            return True
        else:
            self.log_test("Employee Check-in", False, f"Status: {status}, Response: {response}")
            return False

    def test_employee_check_out(self):
        """Test employee check-out"""
        if not self.employee_token:
            self.log_test("Employee Check-out", False, "No employee token available")
            return
            
        success, status, response = self.make_request(
            'POST',
            'attendance/check-out',
            token=self.employee_token
        )
        
        # Check-out might fail if no active check-in or already checked out
        if status == 400:
            self.log_test("Employee Check-out", True, f"Expected behavior: {response.get('detail', 'N/A')}")
        else:
            self.log_test("Employee Check-out", success, f"Status: {status}, Response: {response}")

    def test_employee_attendance_history(self):
        """Test employee attendance history"""
        if not self.employee_token:
            self.log_test("Employee Attendance History", False, "No employee token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'attendance/my-history',
            token=self.employee_token
        )
        
        valid_response = success and isinstance(response, list)
        self.log_test("Employee Attendance History", valid_response, f"Status: {status}, Records: {len(response) if isinstance(response, list) else 'N/A'}")

    def test_employee_leave_request(self):
        """Test employee leave request"""
        if not self.employee_token:
            self.log_test("Employee Leave Request", False, "No employee token available")
            return
            
        success, status, response = self.make_request(
            'POST',
            'leave/request',
            data={
                "start_date": "2024-12-25",
                "end_date": "2024-12-26", 
                "reason": "Test leave request"
            },
            token=self.employee_token
        )
        
        self.log_test("Employee Leave Request", success, f"Status: {status}, Leave ID: {response.get('id', 'N/A')}")

    def test_employee_leave_history(self):
        """Test employee leave history"""
        if not self.employee_token:
            self.log_test("Employee Leave History", False, "No employee token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'leave/my-requests',
            token=self.employee_token
        )
        
        valid_response = success and isinstance(response, list)
        self.log_test("Employee Leave History", valid_response, f"Status: {status}, Records: {len(response) if isinstance(response, list) else 'N/A'}")

    def test_admin_today_summary(self):
        """Test admin today's attendance summary"""
        if not self.admin_token:
            self.log_test("Admin Today Summary", False, "No admin token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'attendance/today-summary',
            token=self.admin_token
        )
        
        valid_response = success and isinstance(response, list)
        self.log_test("Admin Today Summary", valid_response, f"Status: {status}, Records: {len(response) if isinstance(response, list) else 'N/A'}")

    def test_admin_pending_leaves(self):
        """Test admin pending leaves"""
        if not self.admin_token:
            self.log_test("Admin Pending Leaves", False, "No admin token available")
            return
            
        success, status, response = self.make_request(
            'GET',
            'leave/pending',
            token=self.admin_token
        )
        
        valid_response = success and isinstance(response, list)
        self.log_test("Admin Pending Leaves", valid_response, f"Status: {status}, Records: {len(response) if isinstance(response, list) else 'N/A'}")

    def test_role_based_access(self):
        """Test role-based access control"""
        if not self.employee_token:
            self.log_test("Role-based Access Control", False, "No employee token available")
            return
            
        # Employee should not access admin endpoints
        success, status, response = self.make_request(
            'GET',
            'attendance/today-summary',
            token=self.employee_token,
            expected_status=403
        )
        
        self.log_test("Role-based Access Control", success, f"Employee blocked from admin endpoint - Status: {status}")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Infinitetech AI Attendance System API Tests")
        print("=" * 60)
        
        # Authentication Tests
        print("\n📋 Authentication Tests:")
        self.test_admin_login()
        self.test_employee_login()
        self.test_invalid_login()
        self.test_employee_registration()
        self.test_get_current_user_admin()
        self.test_get_current_user_employee()
        
        # Employee Functionality Tests
        print("\n👤 Employee Functionality Tests:")
        self.test_employee_check_in()
        self.test_employee_check_out()
        self.test_employee_attendance_history()
        self.test_employee_leave_request()
        self.test_employee_leave_history()
        
        # Admin Functionality Tests
        print("\n👨‍💼 Admin Functionality Tests:")
        self.test_admin_today_summary()
        self.test_admin_pending_leaves()
        
        # Security Tests
        print("\n🔒 Security Tests:")
        self.test_role_based_access()
        
        # Print Summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed < self.tests_run:
            print("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['name']}: {result['details']}")
        
        return self.tests_passed == self.tests_run

def main():
    tester = InfinitechAttendanceAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())