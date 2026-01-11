import requests
import sys
from datetime import datetime, timezone, time

class BusinessLogicTester:
    def __init__(self, base_url="https://ai-timekeeper-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.employee_token = None
        self.admin_token = None
        self.tests_run = 0
        self.tests_passed = 0

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")

    def make_request(self, method, endpoint, data=None, token=None, expected_status=200):
        """Make HTTP request"""
        url = f"{self.base_url}/api/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            
            success = response.status_code == expected_status
            return success, response.status_code, response.json() if response.content else {}
            
        except Exception as e:
            return False, 0, {"error": str(e)}

    def setup_tokens(self):
        """Get authentication tokens"""
        # Employee login
        success, status, response = self.make_request(
            'POST', 'auth/login',
            data={"email": "john@infinitetech.ai", "password": "john123"}
        )
        if success:
            self.employee_token = response['access_token']
        
        # Admin login
        success, status, response = self.make_request(
            'POST', 'auth/login',
            data={"email": "admin@infinitetech.ai", "password": "admin123"}
        )
        if success:
            self.admin_token = response['access_token']

    def test_late_marking_logic(self):
        """Test that late marking logic works correctly"""
        # Get current attendance to check status
        success, status, response = self.make_request(
            'GET', 'attendance/my-history',
            token=self.employee_token
        )
        
        if success and len(response) > 0:
            today = datetime.now(timezone.utc).date().isoformat()
            today_record = next((r for r in response if r['date'] == today), None)
            
            if today_record:
                # Check if the status is correctly marked based on time
                check_in_time = datetime.fromisoformat(today_record['check_in'].replace('Z', '+00:00'))
                late_threshold = time(9, 30)  # 9:30 AM UTC
                
                expected_status = "Late" if check_in_time.time() > late_threshold else "Present"
                actual_status = today_record['status']
                
                success = expected_status == actual_status
                self.log_test(
                    "Late Marking Logic", 
                    success, 
                    f"Expected: {expected_status}, Actual: {actual_status}, Check-in: {check_in_time.time()}"
                )
            else:
                self.log_test("Late Marking Logic", False, "No attendance record found for today")
        else:
            self.log_test("Late Marking Logic", False, "Could not fetch attendance history")

    def test_duplicate_checkin_prevention(self):
        """Test that users cannot check-in twice on the same day"""
        success, status, response = self.make_request(
            'POST', 'attendance/check-in',
            data={"latitude": 40.7128, "longitude": -74.0060},
            token=self.employee_token,
            expected_status=400
        )
        
        # Should fail with 400 status
        duplicate_prevented = success and "Already checked in today" in str(response.get('detail', ''))
        self.log_test(
            "Duplicate Check-in Prevention", 
            duplicate_prevented, 
            f"Status: {status}, Response: {response.get('detail', 'N/A')}"
        )

    def test_checkout_requires_checkin(self):
        """Test that check-out requires an active check-in"""
        # First, try to check out (should work if already checked in)
        success, status, response = self.make_request(
            'POST', 'attendance/check-out',
            token=self.employee_token
        )
        
        if status == 200:
            # Now try to check out again (should fail)
            success2, status2, response2 = self.make_request(
                'POST', 'attendance/check-out',
                token=self.employee_token,
                expected_status=400
            )
            
            checkout_validation = success2 and "No active check-in found" in str(response2.get('detail', ''))
            self.log_test(
                "Check-out Requires Check-in", 
                checkout_validation, 
                f"Second checkout status: {status2}, Response: {response2.get('detail', 'N/A')}"
            )
        else:
            # If first checkout failed, that's also valid (no active check-in)
            no_active_checkin = "No active check-in found" in str(response.get('detail', ''))
            self.log_test(
                "Check-out Requires Check-in", 
                no_active_checkin, 
                f"Status: {status}, Response: {response.get('detail', 'N/A')}"
            )

    def test_role_based_access_employee_to_admin(self):
        """Test that employees cannot access admin endpoints"""
        # Try to access admin-only endpoint with employee token
        success, status, response = self.make_request(
            'GET', 'attendance/today-summary',
            token=self.employee_token,
            expected_status=403
        )
        
        self.log_test(
            "Role-based Access (Employee→Admin)", 
            success, 
            f"Status: {status}, Should be 403 Forbidden"
        )

    def test_role_based_access_admin_endpoints(self):
        """Test that admin can access admin endpoints"""
        success, status, response = self.make_request(
            'GET', 'attendance/today-summary',
            token=self.admin_token
        )
        
        admin_access_works = success and isinstance(response, list)
        self.log_test(
            "Role-based Access (Admin Endpoints)", 
            admin_access_works, 
            f"Status: {status}, Records: {len(response) if isinstance(response, list) else 'N/A'}"
        )

    def test_geolocation_requirement(self):
        """Test that geolocation is required for check-in"""
        # Try check-in without coordinates (should fail)
        success, status, response = self.make_request(
            'POST', 'attendance/check-in',
            data={},  # No latitude/longitude
            token=self.employee_token,
            expected_status=422  # Validation error
        )
        
        validation_error = status == 422 or status == 400
        self.log_test(
            "Geolocation Requirement", 
            validation_error, 
            f"Status: {status}, Should be 422 or 400 for missing coordinates"
        )

    def test_jwt_token_validation(self):
        """Test JWT token validation"""
        # Try to access protected endpoint with invalid token
        success, status, response = self.make_request(
            'GET', 'auth/me',
            token="invalid_token_12345",
            expected_status=401
        )
        
        self.log_test(
            "JWT Token Validation", 
            success, 
            f"Status: {status}, Should be 401 Unauthorized"
        )

    def run_all_tests(self):
        """Run all business logic tests"""
        print("🧪 Starting Business Logic Tests")
        print("=" * 50)
        
        # Setup authentication
        self.setup_tokens()
        
        if not self.employee_token or not self.admin_token:
            print("❌ Failed to get authentication tokens")
            return False
        
        print("✅ Authentication tokens obtained")
        
        # Run tests
        self.test_late_marking_logic()
        self.test_duplicate_checkin_prevention()
        self.test_checkout_requires_checkin()
        self.test_role_based_access_employee_to_admin()
        self.test_role_based_access_admin_endpoints()
        self.test_geolocation_requirement()
        self.test_jwt_token_validation()
        
        # Print summary
        print("\n" + "=" * 50)
        print(f"📊 Business Logic Tests: {self.tests_passed}/{self.tests_run} passed")
        
        return self.tests_passed == self.tests_run

def main():
    tester = BusinessLogicTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())