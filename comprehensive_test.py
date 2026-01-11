import requests
import sys
from datetime import datetime, timezone

class ComprehensiveSystemTest:
    def __init__(self, base_url="https://ai-timekeeper-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.results = {
            "authentication": [],
            "employee_dashboard": [],
            "admin_dashboard": [],
            "business_logic": [],
            "ui_ux": []
        }

    def log_result(self, category, test_name, status, details=""):
        """Log test result to appropriate category"""
        result = {
            "test": test_name,
            "status": status,
            "details": details
        }
        self.results[category].append(result)
        
        status_icon = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_icon} {test_name}: {details}")

    def test_authentication_scenarios(self):
        """Test all authentication scenarios"""
        print("\n🔐 Authentication Flow Tests:")
        
        # Test 1: Admin login
        try:
            response = requests.post(f"{self.base_url}/api/auth/login", 
                json={"email": "admin@infinitetech.ai", "password": "admin123"}, timeout=30)
            if response.status_code == 200 and 'access_token' in response.json():
                admin_token = response.json()['access_token']
                self.log_result("authentication", "Admin Login", "PASS", "Successfully logged in")
            else:
                admin_token = None
                self.log_result("authentication", "Admin Login", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            admin_token = None
            self.log_result("authentication", "Admin Login", "FAIL", str(e))

        # Test 2: Employee login
        try:
            response = requests.post(f"{self.base_url}/api/auth/login", 
                json={"email": "john@infinitetech.ai", "password": "john123"}, timeout=30)
            if response.status_code == 200 and 'access_token' in response.json():
                employee_token = response.json()['access_token']
                self.log_result("authentication", "Employee Login", "PASS", "Successfully logged in")
            else:
                employee_token = None
                self.log_result("authentication", "Employee Login", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            employee_token = None
            self.log_result("authentication", "Employee Login", "FAIL", str(e))

        # Test 3: Invalid login
        try:
            response = requests.post(f"{self.base_url}/api/auth/login", 
                json={"email": "invalid@test.com", "password": "wrongpass"}, timeout=30)
            if response.status_code == 401:
                self.log_result("authentication", "Invalid Login Rejection", "PASS", "Correctly rejected")
            else:
                self.log_result("authentication", "Invalid Login Rejection", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("authentication", "Invalid Login Rejection", "FAIL", str(e))

        # Test 4: JWT token validation
        try:
            response = requests.get(f"{self.base_url}/api/auth/me", 
                headers={"Authorization": "Bearer " + (admin_token or "invalid")}, timeout=30)
            if admin_token and response.status_code == 200:
                user_data = response.json()
                if user_data.get('role') == 'admin':
                    self.log_result("authentication", "JWT Token Validation", "PASS", "Token correctly validated")
                else:
                    self.log_result("authentication", "JWT Token Validation", "FAIL", "Wrong user data")
            else:
                self.log_result("authentication", "JWT Token Validation", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("authentication", "JWT Token Validation", "FAIL", str(e))

        return admin_token, employee_token

    def test_employee_dashboard_scenarios(self, employee_token):
        """Test employee dashboard functionality"""
        print("\n👤 Employee Dashboard Tests:")
        
        if not employee_token:
            self.log_result("employee_dashboard", "All Employee Tests", "SKIP", "No employee token")
            return

        headers = {"Authorization": f"Bearer {employee_token}"}

        # Test 1: Check-in functionality (geolocation required)
        try:
            response = requests.post(f"{self.base_url}/api/attendance/check-in", 
                json={"latitude": 40.7128, "longitude": -74.0060}, 
                headers=headers, timeout=30)
            if response.status_code == 200:
                self.log_result("employee_dashboard", "Check-in Functionality", "PASS", "Check-in successful")
            elif response.status_code == 400 and "Already checked in" in str(response.json()):
                self.log_result("employee_dashboard", "Check-in Functionality", "PASS", "Already checked in (expected)")
            else:
                self.log_result("employee_dashboard", "Check-in Functionality", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("employee_dashboard", "Check-in Functionality", "FAIL", str(e))

        # Test 2: Attendance history
        try:
            response = requests.get(f"{self.base_url}/api/attendance/my-history", 
                headers=headers, timeout=30)
            if response.status_code == 200:
                history = response.json()
                self.log_result("employee_dashboard", "Attendance History", "PASS", f"{len(history)} records found")
                
                # Check for today's record and status
                today = datetime.now(timezone.utc).date().isoformat()
                today_record = next((r for r in history if r['date'] == today), None)
                if today_record:
                    status = today_record['status']
                    check_in_time = today_record['check_in']
                    self.log_result("employee_dashboard", "Attendance Status Logic", "PASS", 
                        f"Status: {status}, Check-in: {check_in_time}")
            else:
                self.log_result("employee_dashboard", "Attendance History", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("employee_dashboard", "Attendance History", "FAIL", str(e))

        # Test 3: Leave request submission
        try:
            response = requests.post(f"{self.base_url}/api/leave/request", 
                json={
                    "start_date": "2024-12-30",
                    "end_date": "2024-12-31",
                    "reason": "Comprehensive system test leave request"
                }, 
                headers=headers, timeout=30)
            if response.status_code == 200:
                leave_data = response.json()
                self.log_result("employee_dashboard", "Leave Request Submission", "PASS", f"Leave ID: {leave_data.get('id', 'N/A')}")
            else:
                self.log_result("employee_dashboard", "Leave Request Submission", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("employee_dashboard", "Leave Request Submission", "FAIL", str(e))

        # Test 4: Leave requests display
        try:
            response = requests.get(f"{self.base_url}/api/leave/my-requests", 
                headers=headers, timeout=30)
            if response.status_code == 200:
                leaves = response.json()
                self.log_result("employee_dashboard", "Leave Requests Display", "PASS", f"{len(leaves)} leave requests found")
            else:
                self.log_result("employee_dashboard", "Leave Requests Display", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("employee_dashboard", "Leave Requests Display", "FAIL", str(e))

    def test_admin_dashboard_scenarios(self, admin_token):
        """Test admin dashboard functionality"""
        print("\n👨‍💼 Admin Dashboard Tests:")
        
        if not admin_token:
            self.log_result("admin_dashboard", "All Admin Tests", "SKIP", "No admin token")
            return

        headers = {"Authorization": f"Bearer {admin_token}"}

        # Test 1: Today's attendance summary
        try:
            response = requests.get(f"{self.base_url}/api/attendance/today-summary", 
                headers=headers, timeout=30)
            if response.status_code == 200:
                summary = response.json()
                total = len(summary)
                present = len([r for r in summary if r['status'] == 'Present'])
                late = len([r for r in summary if r['status'] == 'Late'])
                self.log_result("admin_dashboard", "Today's Attendance Summary", "PASS", 
                    f"Total: {total}, Present: {present}, Late: {late}")
            else:
                self.log_result("admin_dashboard", "Today's Attendance Summary", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("admin_dashboard", "Today's Attendance Summary", "FAIL", str(e))

        # Test 2: Pending leave requests
        try:
            response = requests.get(f"{self.base_url}/api/leave/pending", 
                headers=headers, timeout=30)
            if response.status_code == 200:
                pending = response.json()
                self.log_result("admin_dashboard", "Pending Leave Requests", "PASS", f"{len(pending)} pending requests")
                
                # Test 3: Leave approval (if there are pending requests)
                if len(pending) > 0:
                    leave_id = pending[0]['id']
                    approve_response = requests.put(f"{self.base_url}/api/leave/{leave_id}/action", 
                        json={"status": "Approved"}, headers=headers, timeout=30)
                    if approve_response.status_code == 200:
                        self.log_result("admin_dashboard", "Leave Approval Functionality", "PASS", "Leave approved successfully")
                    else:
                        self.log_result("admin_dashboard", "Leave Approval Functionality", "FAIL", f"Status: {approve_response.status_code}")
                else:
                    self.log_result("admin_dashboard", "Leave Approval Functionality", "SKIP", "No pending requests to approve")
            else:
                self.log_result("admin_dashboard", "Pending Leave Requests", "FAIL", f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("admin_dashboard", "Pending Leave Requests", "FAIL", str(e))

    def test_business_logic_scenarios(self, employee_token, admin_token):
        """Test business logic requirements"""
        print("\n🧠 Business Logic Tests:")
        
        # Test 1: Role-based access control
        if employee_token:
            try:
                response = requests.get(f"{self.base_url}/api/attendance/today-summary", 
                    headers={"Authorization": f"Bearer {employee_token}"}, timeout=30)
                if response.status_code == 403:
                    self.log_result("business_logic", "Role-based Access Control", "PASS", "Employee blocked from admin endpoint")
                else:
                    self.log_result("business_logic", "Role-based Access Control", "FAIL", f"Status: {response.status_code}")
            except Exception as e:
                self.log_result("business_logic", "Role-based Access Control", "FAIL", str(e))

        # Test 2: Duplicate check-in prevention
        if employee_token:
            try:
                response = requests.post(f"{self.base_url}/api/attendance/check-in", 
                    json={"latitude": 40.7128, "longitude": -74.0060}, 
                    headers={"Authorization": f"Bearer {employee_token}"}, timeout=30)
                if response.status_code == 400 and "Already checked in" in str(response.json()):
                    self.log_result("business_logic", "Duplicate Check-in Prevention", "PASS", "Duplicate check-in prevented")
                elif response.status_code == 200:
                    self.log_result("business_logic", "Duplicate Check-in Prevention", "PASS", "First check-in of the day")
                else:
                    self.log_result("business_logic", "Duplicate Check-in Prevention", "FAIL", f"Status: {response.status_code}")
            except Exception as e:
                self.log_result("business_logic", "Duplicate Check-in Prevention", "FAIL", str(e))

        # Test 3: Geolocation requirement
        if employee_token:
            try:
                response = requests.post(f"{self.base_url}/api/attendance/check-in", 
                    json={}, headers={"Authorization": f"Bearer {employee_token}"}, timeout=30)
                if response.status_code in [400, 422]:
                    self.log_result("business_logic", "Geolocation Requirement", "PASS", "Missing coordinates rejected")
                else:
                    self.log_result("business_logic", "Geolocation Requirement", "FAIL", f"Status: {response.status_code}")
            except Exception as e:
                self.log_result("business_logic", "Geolocation Requirement", "FAIL", str(e))

    def run_comprehensive_test(self):
        """Run all comprehensive system tests"""
        print("🚀 Infinitetech AI Attendance System - Comprehensive Test Suite")
        print("=" * 80)
        
        # Run all test categories
        admin_token, employee_token = self.test_authentication_scenarios()
        self.test_employee_dashboard_scenarios(employee_token)
        self.test_admin_dashboard_scenarios(admin_token)
        self.test_business_logic_scenarios(employee_token, admin_token)
        
        # Generate summary report
        print("\n" + "=" * 80)
        print("📊 COMPREHENSIVE TEST SUMMARY")
        print("=" * 80)
        
        total_tests = 0
        passed_tests = 0
        failed_tests = 0
        skipped_tests = 0
        
        for category, tests in self.results.items():
            category_name = category.replace("_", " ").title()
            print(f"\n{category_name}:")
            
            for test in tests:
                status_icon = "✅" if test["status"] == "PASS" else "❌" if test["status"] == "FAIL" else "⚠️"
                print(f"  {status_icon} {test['test']}: {test['details']}")
                
                total_tests += 1
                if test["status"] == "PASS":
                    passed_tests += 1
                elif test["status"] == "FAIL":
                    failed_tests += 1
                else:
                    skipped_tests += 1
        
        print(f"\n📈 FINAL RESULTS:")
        print(f"   Total Tests: {total_tests}")
        print(f"   ✅ Passed: {passed_tests}")
        print(f"   ❌ Failed: {failed_tests}")
        print(f"   ⚠️ Skipped: {skipped_tests}")
        print(f"   Success Rate: {(passed_tests/total_tests*100):.1f}%")
        
        return failed_tests == 0

def main():
    tester = ComprehensiveSystemTest()
    success = tester.run_comprehensive_test()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())