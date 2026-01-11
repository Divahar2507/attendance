import { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import { format } from "date-fns";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const EmployeeDashboard = ({ user, onLogout }) => {
  const [attendance, setAttendance] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [todayAttendance, setTodayAttendance] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showLeaveModal, setShowLeaveModal] = useState(false);
  const [leaveForm, setLeaveForm] = useState({
    start_date: "",
    end_date: "",
    reason: ""
  });

  const token = localStorage.getItem("token");
  const axiosConfig = {
    headers: { Authorization: `Bearer ${token}` }
  };

  useEffect(() => {
    fetchAttendance();
    fetchLeaves();
  }, []);

  const fetchAttendance = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/attendance/my-history`, axiosConfig);
      setAttendance(response.data);
      
      const today = new Date().toISOString().split('T')[0];
      const todayRecord = response.data.find(record => record.date === today);
      setTodayAttendance(todayRecord);
    } catch (error) {
      toast.error("Failed to fetch attendance");
    }
  };

  const fetchLeaves = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/leave/my-requests`, axiosConfig);
      setLeaves(response.data);
    } catch (error) {
      toast.error("Failed to fetch leave requests");
    }
  };

  const handleCheckIn = async () => {
    if (!navigator.geolocation) {
      toast.error("Geolocation is not supported by your browser");
      return;
    }

    setLoading(true);
    
    const options = {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 0
    };

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          await axios.post(
            `${BACKEND_URL}/api/attendance/check-in`,
            {
              latitude: position.coords.latitude,
              longitude: position.coords.longitude
            },
            axiosConfig
          );
          toast.success("Checked in successfully!");
          fetchAttendance();
        } catch (error) {
          toast.error(error.response?.data?.detail || "Check-in failed");
        } finally {
          setLoading(false);
        }
      },
      (error) => {
        setLoading(false);
        let errorMessage = "Unable to get your location. ";
        
        switch(error.code) {
          case error.PERMISSION_DENIED:
            errorMessage += "Please allow location access in your browser settings.";
            toast.error(errorMessage, { duration: 6000 });
            // Show detailed instructions
            setTimeout(() => {
              toast.info("Click the lock icon in address bar → Site settings → Allow Location", { duration: 8000 });
            }, 500);
            break;
          case error.POSITION_UNAVAILABLE:
            errorMessage += "Location information is unavailable. Please check your device settings.";
            toast.error(errorMessage, { duration: 5000 });
            break;
          case error.TIMEOUT:
            errorMessage += "Location request timed out. Please try again.";
            toast.error(errorMessage, { duration: 5000 });
            break;
          default:
            errorMessage += "An unknown error occurred.";
            toast.error(errorMessage, { duration: 5000 });
        }
      },
      options
    );
  };

  const handleCheckOut = async () => {
    setLoading(true);
    try {
      await axios.post(`${BACKEND_URL}/api/attendance/check-out`, {}, axiosConfig);
      toast.success("Checked out successfully!");
      fetchAttendance();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Check-out failed");
    } finally {
      setLoading(false);
    }
  };

  const handleLeaveRequest = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${BACKEND_URL}/api/leave/request`, leaveForm, axiosConfig);
      toast.success("Leave request submitted!");
      setShowLeaveModal(false);
      setLeaveForm({ start_date: "", end_date: "", reason: "" });
      fetchLeaves();
    } catch (error) {
      toast.error("Failed to submit leave request");
    }
  };

  const formatDateTime = (isoString) => {
    if (!isoString) return "N/A";
    return format(new Date(isoString), "MMM dd, yyyy hh:mm a");
  };

  return (
    <div className="min-h-screen p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="glass-card p-6 mb-6 flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-gray-800">Welcome, {user.full_name}!</h1>
            <p className="text-gray-600 mt-1">Employee Dashboard</p>
          </div>
          <button
            data-testid="logout-btn"
            onClick={onLogout}
            className="btn-secondary"
          >
            Logout
          </button>
        </div>

        {/* Check-in/Check-out Section */}
        <div className="glass-card p-8 mb-6">
          <h2 className="text-2xl font-bold text-gray-800 mb-4">Today's Attendance</h2>
          
          {/* Location Permission Info */}
          {!todayAttendance && (
            <div className="mb-6 p-4 bg-blue-50 border-l-4 border-blue-500 rounded-lg">
              <div className="flex items-start">
                <svg className="w-5 h-5 text-blue-500 mt-0.5 mr-3 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                </svg>
                <div>
                  <p className="text-sm font-semibold text-blue-800 mb-1">Location Access Required</p>
                  <p className="text-xs text-blue-700">
                    Check-in requires location access. If prompted, please allow location permissions. 
                    <br />
                    <span className="font-semibold">Tip:</span> Click the lock/info icon in your browser's address bar → Site settings → Allow Location
                  </p>
                </div>
              </div>
            </div>
          )}
          
          <div className="flex gap-4 items-center">
            {!todayAttendance ? (
              <button
                data-testid="check-in-btn"
                onClick={handleCheckIn}
                disabled={loading}
                className="btn-primary"
              >
                {loading ? "Processing..." : "Check In"}
              </button>
            ) : (
              <>
                <div className="flex-1">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="stat-card">
                      <p className="text-sm text-gray-600 mb-1">Status</p>
                      <span className={`status-badge status-${todayAttendance.status.toLowerCase()}`}>
                        {todayAttendance.status}
                      </span>
                    </div>
                    <div className="stat-card">
                      <p className="text-sm text-gray-600 mb-1">Check In</p>
                      <p className="font-semibold text-gray-800">
                        {formatDateTime(todayAttendance.check_in)}
                      </p>
                    </div>
                    <div className="stat-card">
                      <p className="text-sm text-gray-600 mb-1">Check Out</p>
                      <p className="font-semibold text-gray-800">
                        {todayAttendance.check_out ? formatDateTime(todayAttendance.check_out) : "Not yet"}
                      </p>
                    </div>
                  </div>
                </div>
                {!todayAttendance.check_out && (
                  <button
                    data-testid="check-out-btn"
                    onClick={handleCheckOut}
                    disabled={loading}
                    className="btn-primary"
                  >
                    {loading ? "Processing..." : "Check Out"}
                  </button>
                )}
              </>
            )}
          </div>
        </div>

        {/* Leave Request Section */}
        <div className="glass-card p-8 mb-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-bold text-gray-800">Leave Requests</h2>
            <button
              data-testid="request-leave-btn"
              onClick={() => setShowLeaveModal(true)}
              className="btn-primary"
            >
              Request Leave
            </button>
          </div>

          {leaves.length > 0 ? (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Start Date</th>
                    <th>End Date</th>
                    <th>Reason</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {leaves.map((leave) => (
                    <tr key={leave.id}>
                      <td>{leave.start_date}</td>
                      <td>{leave.end_date}</td>
                      <td>{leave.reason}</td>
                      <td>
                        <span className={`status-badge status-${leave.status.toLowerCase()}`}>
                          {leave.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-600 text-center py-8">No leave requests yet</p>
          )}
        </div>

        {/* Attendance History */}
        <div className="glass-card p-8">
          <h2 className="text-2xl font-bold text-gray-800 mb-6">Attendance History</h2>
          {attendance.length > 0 ? (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Check In</th>
                    <th>Check Out</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {attendance.map((record) => (
                    <tr key={record.id}>
                      <td>{record.date}</td>
                      <td>{formatDateTime(record.check_in)}</td>
                      <td>{record.check_out ? formatDateTime(record.check_out) : "N/A"}</td>
                      <td>
                        <span className={`status-badge status-${record.status.toLowerCase()}`}>
                          {record.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-600 text-center py-8">No attendance records yet</p>
          )}
        </div>
      </div>

      {/* Leave Request Modal */}
      {showLeaveModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="glass-card w-full max-w-md p-8">
            <h3 className="text-2xl font-bold text-gray-800 mb-6">Request Leave</h3>
            <form onSubmit={handleLeaveRequest} className="space-y-4">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">
                  Start Date
                </label>
                <input
                  data-testid="leave-start-date"
                  type="date"
                  className="input-field"
                  value={leaveForm.start_date}
                  onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })}
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">
                  End Date
                </label>
                <input
                  data-testid="leave-end-date"
                  type="date"
                  className="input-field"
                  value={leaveForm.end_date}
                  onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })}
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">
                  Reason
                </label>
                <textarea
                  data-testid="leave-reason"
                  className="input-field"
                  rows="4"
                  value={leaveForm.reason}
                  onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })}
                  required
                />
              </div>
              <div className="flex gap-4">
                <button
                  data-testid="submit-leave-btn"
                  type="submit"
                  className="btn-primary flex-1"
                >
                  Submit
                </button>
                <button
                  data-testid="cancel-leave-btn"
                  type="button"
                  onClick={() => setShowLeaveModal(false)}
                  className="btn-secondary flex-1"
                >
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default EmployeeDashboard;
