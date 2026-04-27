import { API_ENDPOINTS } from "@/config/api";

export interface Student {
  id: string;
  name: string;
  grade?: string;
}

export interface AttendanceRecord {
  studentId: string;
  date: string;
  status: "present" | "absent" | "unmarked";
  timestamp: string;
}

const defaultStudents: Student[] = [
  { id: "S001", name: "Aisha Johnson" },
  { id: "S002", name: "Brian Kim" },
  { id: "S003", name: "Carlos Rivera" },
  { id: "S004", name: "Diana Osei" },
  { id: "S005", name: "Elijah Patel" },
];

export function getStudents(): Student[] {
  const stored = localStorage.getItem("students");
  return stored ? JSON.parse(stored) : defaultStudents;
}

export function saveStudents(students: Student[]): void {
  localStorage.setItem("students", JSON.stringify(students));
  // Also persist to backend (fire and forget)
  fetch(API_ENDPOINTS.students, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(students),
  }).catch((err) => console.error("Failed to save students to backend:", err));
}

export async function fetchStudentsFromBackend(): Promise<Student[]> {
  const res = await fetch(API_ENDPOINTS.students);
  if (!res.ok) throw new Error("Failed to fetch students");
  return res.json();
}

export async function addStudent(name: string, grade?: string): Promise<{
  success: boolean;
  student?: Student;
  error?: string;
}> {
  try {
    const response = await fetch(API_ENDPOINTS.students, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ student: { name, grade: grade || "" } }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.error || "Failed to add student",
      };
    }

    const data = await response.json();
    if (data.success && data.student) {
      return { success: true, student: data.student };
    }

    return { success: false, error: "Failed to add student" };
  } catch (error) {
    console.error("Error adding student:", error);
    return {
      success: false,
      error: error instanceof Error ? error.message : "Network error",
    };
  }
}

export async function updateStudent(
  id: string,
  name: string
): Promise<{
  success: boolean;
  student?: Student;
  error?: string;
}> {
  try {
    const response = await fetch(`${API_ENDPOINTS.students}/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });

    if (!response.ok) {
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.error || "Failed to update student",
      };
    }

    const data = await response.json();
    if (data.success && data.student) {
      return { success: true, student: data.student };
    }

    return { success: false, error: "Failed to update student" };
  } catch (error) {
    console.error("Error updating student:", error);
    return {
      success: false,
      error: error instanceof Error ? error.message : "Network error",
    };
  }
}

export async function deleteStudent(id: string): Promise<{
  success: boolean;
  error?: string;
}> {
  try {
    const response = await fetch(`${API_ENDPOINTS.students}/${id}`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
    });

    if (!response.ok) {
      const errorData = await response.json();
      return {
        success: false,
        error: errorData.error || "Failed to delete student",
      };
    }

    const data = await response.json();
    if (data.success) {
      return { success: true };
    }

    return { success: false, error: "Failed to delete student" };
  } catch (error) {
    console.error("Error deleting student:", error);
    return {
      success: false,
      error: error instanceof Error ? error.message : "Network error",
    };
  }
}

export function getInitials(name: string): string {
  return name.split(" ").map(n => n[0]).join("").toUpperCase();
}

export function getAvatarColor(name: string): string {
  const colors = [
    "bg-primary", "bg-accent", "bg-destructive",
    "hsl(200, 70%, 45%)", "hsl(280, 60%, 50%)", "hsl(30, 80%, 50%)",
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  const idx = Math.abs(hash) % colors.length;
  return colors[idx];
}
