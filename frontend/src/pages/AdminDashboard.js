import { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import { format } from "date-fns";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const AdminDashboard = ({ user, onLogout }) => {
  const [todaySummary, setTodaySummary] = useState([]);
  const [pendingLeaves, setPendingLeaves] = useState([]);
  const [stats, setStats] = useState({
    present: 0,
    late: 0,
    total: 0
  });

  const token = localStorage.getItem("token");
  const axiosConfig = {
    headers: { Authorization: `Bearer ${token}` }
  };

  useEffect(() => {
    fetchTodaySummary();
    fetchPendingLeaves();
  }, []);

  const fetchTodaySummary = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/attendance/today-summary`, axiosConfig);
      setTodaySummary(response.data);
      
      const present = response.data.filter(r => r.status === "Present").length;
      const late = response.data.filter(r => r.status === "Late").length;
      setStats({ present, late, total: response.data.length });
    } catch (error) {
      toast.error("Failed to fetch today's summary");
    }
  };

  const fetchPendingLeaves = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/leave/pending`, axiosConfig);
      setPendingLeaves(response.data);
    } catch (error) {
      toast.error("Failed to fetch pending leaves");
    }
  };

  const handleLeaveAction = async (leaveId, status) => {
    try {
      await axios.put(
        `${BACKEND_URL}/api/leave/${leaveId}/action`,
        { status },
        axiosConfig
      );
      toast.success(`Leave request ${status.toLowerCase()} successfully!`);
      fetchPendingLeaves();
    } catch (error) {
      toast.error("Failed to process leave request");
    }
  };

  const exportToCSV = () => {
    const headers = ["Employee Name", "Check In", "Check Out", "Status"];
    const rows = todaySummary.map(record => [
      record.user_name,
      format(new Date(record.check_in), "MMM dd, yyyy hh:mm a"),
      record.check_out ? format(new Date(record.check_out), "MMM dd, yyyy hh:mm a") : "N/A",
      record.status
    ]);

    const csvContent = [
      headers.join(","),
      ...rows.map(row => row.join(","))
    ].join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `attendance_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    toast.success("Attendance exported successfully!");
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
            <h1 className="text-3xl font-bold text-gray-800">Admin Dashboard</h1>
            <p className="text-gray-600 mt-1">Infinitetech AI Attendance System</p>
          </div>
          <button
            data-testid="admin-logout-btn"
            onClick={onLogout}
            className="btn-secondary"
          >
            Logout
          </button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
          <div className="stat-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600 mb-1">Total Check-ins</p>
                <p className="text-4xl font-bold text-gray-800">{stats.total}</p>
              </div>
              <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center">
                <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              </div>
            </div>
          </div>

          <div className="stat-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600 mb-1">On Time</p>
                <p className="text-4xl font-bold text-green-600">{stats.present}</p>
              </div>
              <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
                <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
            </div>
          </div>

          <div className="stat-card">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-600 mb-1">Late Arrivals</p>
                <p className="text-4xl font-bold text-orange-600">{stats.late}</p>
              </div>
              <div className="w-16 h-16 bg-orange-100 rounded-full flex items-center justify-center">
                <svg className="w-8 h-8 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
            </div>
          </div>
        </div>

        {/* Today's Attendance */}
        <div className="glass-card p-8 mb-6">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-bold text-gray-800">Today's Attendance</h2>
            <button
              data-testid="export-csv-btn"
              onClick={exportToCSV}
              className="btn-primary"
              disabled={todaySummary.length === 0}
            >
              Export CSV
            </button>
          </div>

          {todaySummary.length > 0 ? (
            <div className="table-container">
              <table>
                <thead>
                  <tr>
                    <th>Employee Name</th>
                    <th>Check In</th>
                    <th>Check Out</th>
                    <th>Status</th>
                    <th>Location</th>
                  </tr>
                </thead>
                <tbody>
                  {todaySummary.map((record) => (
                    <tr key={record.id}>
                      <td>{record.user_name}</td>
                      <td>{formatDateTime(record.check_in)}</td>
                      <td>{record.check_out ? formatDateTime(record.check_out) : "Active"}</td>
                      <td>
                        <span className={`status-badge status-${record.status.toLowerCase()}`}>
                          {record.status}
                        </span>
                      </td>
                      <td className="text-xs text-gray-500">
                        {record.latitude.toFixed(4)}, {record.longitude.toFixed(4)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-600 text-center py-8">No attendance records for today</p>
          )}
        </div>

        {/* Pending Leave Requests */}
        <div className="glass-card p-8">
          <h2 className="text-2xl font-bold text-gray-800 mb-6">Pending Leave Requests</h2>
          {pendingLeaves.length > 0 ? (
            <div className="space-y-4">
              {pendingLeaves.map((leave) => (
                <div key={leave.id} className="stat-card border-l-4 border-blue-500">
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <h3 className="font-bold text-lg text-gray-800 mb-2">{leave.user_name}</h3>
                      <div className="grid grid-cols-2 gap-4 mb-3">
                        <div>
                          <p className="text-sm text-gray-600">Start Date</p>
                          <p className="font-semibold text-gray-800">{leave.start_date}</p>
                        </div>
                        <div>
                          <p className="text-sm text-gray-600">End Date</p>
                          <p className="font-semibold text-gray-800">{leave.end_date}</p>
                        </div>
                      </div>
                      <div>
                        <p className="text-sm text-gray-600 mb-1">Reason</p>
                        <p className="text-gray-800">{leave.reason}</p>
                      </div>
                    </div>
                    <div className="flex gap-2 ml-4">
                      <button
                        data-testid={`approve-leave-${leave.id}`}
                        onClick={() => handleLeaveAction(leave.id, "Approved")}
                        className="px-6 py-2 bg-green-500 text-white rounded-lg font-semibold hover:bg-green-600 transition-all"
                      >
                        Approve
                      </button>
                      <button
                        data-testid={`reject-leave-${leave.id}`}
                        onClick={() => handleLeaveAction(leave.id, "Rejected")}
                        className="px-6 py-2 bg-red-500 text-white rounded-lg font-semibold hover:bg-red-600 transition-all"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-600 text-center py-8">No pending leave requests</p>
          )}
        </div>
      </div>
    </div>
  );
};

export default AdminDashboard;
