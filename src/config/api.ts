/**
 * Centralized API configuration
 * All API endpoints are defined here for easy switching between dev/prod environments
 */

const API_BASE_URL = "http://localhost:3001";

export const API_ENDPOINTS = {
  students: `${API_BASE_URL}/api/students`,
  syncAttendance: `${API_BASE_URL}/api/sync-attendance`,
  health: `${API_BASE_URL}/api/health`,
};

export default API_BASE_URL;
