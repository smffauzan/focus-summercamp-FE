from flask import Flask, request, jsonify
from flask_cors import CORS
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from dotenv import load_dotenv
import os
import json
import sys

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# ============================================
# ENV VARIABLE VALIDATION ON STARTUP
# ============================================
print("\n🔍 Validating environment variables...")
required_env_vars = ["GOOGLE_SHEET_ID", "GOOGLE_SERVICE_ACCOUNT_KEY"]
startup_valid = True

for key in required_env_vars:
    if not os.environ.get(key):
        print(f"❌ Missing env variable: {key}")
        startup_valid = False
    else:
        print(f"✅ {key} is set")

if os.environ.get("GOOGLE_SERVICE_ACCOUNT_KEY"):
    try:
        creds = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_KEY"])
        print(f"✅ GOOGLE_SERVICE_ACCOUNT_KEY is valid JSON")
        print(f"   Service Account Email: {creds.get('client_email')}")
    except json.JSONDecodeError as e:
        print(f"❌ GOOGLE_SERVICE_ACCOUNT_KEY is not valid JSON: {e}")
        startup_valid = False

if not startup_valid:
    print("\n❌ Startup validation failed. Exiting.")
    sys.exit(1)

print("✅ All environment variables validated!\n")


# ============================================
# STUDENTS MANAGEMENT
# ============================================
STUDENTS_FILE = "students.json"

def load_students():
    """Load students from students.json or return defaults"""
    if os.path.exists(STUDENTS_FILE):
        try:
            with open(STUDENTS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading students.json: {e}")
    
    # Return default students if file doesn't exist
    return [
        {"id": "S001", "name": "Aisha Johnson"},
        {"id": "S002", "name": "Brian Kim"},
        {"id": "S003", "name": "Carlos Rivera"},
        {"id": "S004", "name": "Diana Osei"},
        {"id": "S005", "name": "Elijah Patel"},
    ]

def save_students(students):
    """Save students to students.json"""
    try:
        with open(STUDENTS_FILE, "w") as f:
            json.dump(students, f, indent=2)
    except Exception as e:
        raise Exception(f"Failed to save students: {str(e)}")


# ============================================
# GOOGLE SHEETS CLIENT
# ============================================
def get_sheets_client():
    """Create and return authenticated Google Sheets client"""
    try:
        credentials_json = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_KEY"])
        creds = Credentials.from_service_account_info(
            credentials_json,
            scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        return build("sheets", "v4", credentials=creds)
    except Exception as e:
        raise Exception(f"Failed to create Sheets client: {str(e)}")


# ============================================
# ENDPOINTS
# ============================================

@app.route("/api/health", methods=["GET"])
def health():
    """Verify service account auth is working"""
    try:
        credentials_json = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_KEY"])
        return jsonify({
            "success": True,
            "serviceAccountEmail": credentials_json.get("client_email"),
            "sheetId": os.environ.get("GOOGLE_SHEET_ID")
        }), 200
    except Exception as e:
        print(f"Health check error: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/students", methods=["GET"])
def get_students():
    """Get all students"""
    try:
        students = load_students()
        return jsonify(students), 200
    except Exception as e:
        print(f"Error getting students: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/students", methods=["POST"])
def update_students():
    """Update/save students list"""
    try:
        students = request.get_json()
        if not isinstance(students, list):
            return jsonify({
                "success": False,
                "error": "Students must be a list"
            }), 400
        
        save_students(students)
        return jsonify({"success": True}), 200
    except Exception as e:
        print(f"Error saving students: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/sync-attendance", methods=["POST"])
def sync_attendance():
    """
    Sync attendance records to Google Sheets
    
    Expected JSON body:
    {
        "records": [
            {"studentId": "S001", "studentName": "John Doe", "status": "present"},
            {"studentId": "S002", "studentName": "Jane Smith", "status": "absent"}
        ],
        "date": "2024-01-15"
    }
    """
    try:
        data = request.get_json()
        
        # Validate input
        if not data or not isinstance(data, dict):
            return jsonify({
                "success": False,
                "error": "Request body must be JSON"
            }), 400
        
        records = data.get("records")
        date = data.get("date")
        
        if not records or not isinstance(records, list) or not date:
            return jsonify({
                "success": False,
                "error": "Missing or invalid records/date in request body"
            }), 400
        
        if not os.environ.get("GOOGLE_SHEET_ID"):
            return jsonify({
                "success": False,
                "error": "GOOGLE_SHEET_ID environment variable not set"
            }), 500
        
        if not os.environ.get("GOOGLE_SERVICE_ACCOUNT_KEY"):
            return jsonify({
                "success": False,
                "error": "GOOGLE_SERVICE_ACCOUNT_KEY environment variable not set"
            }), 500
        
        # Parse credentials
        try:
            credentials_json = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_KEY"])
        except json.JSONDecodeError as e:
            return jsonify({
                "success": False,
                "error": "Failed to parse GOOGLE_SERVICE_ACCOUNT_KEY JSON"
            }), 500
        
        # Create Sheets client
        sheets = get_sheets_client()
        spreadsheet_id = os.environ["GOOGLE_SHEET_ID"]
        
        # ========================================
        # MATRIX/PIVOT LAYOUT SYNC
        # Structure: s_id, student_name, date1, date2, ...
        # ========================================
        
        # Step 1: Read entire sheet
        result = sheets.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range="Sheet1"
        ).execute()
        
        rows = result.get("values", [])
        
        # Step 2: Parse or initialize header row
        # Header format: [s_id, student_name, date1, date2, ...]
        if len(rows) == 0:
            rows.append(["s_id", "student_name"])  # Initialize with base headers
        
        header = rows[0]
        
        # Ensure first two columns are s_id and student_name
        if len(header) < 2 or header[0] != "s_id" or header[1] != "student_name":
            header = ["s_id", "student_name"] + header[2:] if len(header) > 2 else ["s_id", "student_name"]
            rows[0] = header
        
        # Step 3: Add new date column if it doesn't exist
        date_col_index = None
        try:
            date_col_index = header.index(date)
            print(f"📅 Date column {date} already exists at index {date_col_index}")
        except ValueError:
            header.append(date)
            date_col_index = len(header) - 1
            print(f"📅 Added new date column: {date} at index {date_col_index}")
        
        # Step 4: Build a map of s_id -> row index
        student_row_map = {}
        for i in range(1, len(rows)):
            if rows[i] and len(rows[i]) > 0 and rows[i][0]:
                student_row_map[rows[i][0]] = i
        
        # Step 5: Update or add rows for each record
        for record in records:
            student_id = record.get("studentId")
            student_name = record.get("studentName")
            status = record.get("status")
            
            if not student_id or not student_name:
                continue
            
            status_char = "P" if status == "present" else "A"
            
            if student_id in student_row_map:
                # Update existing row
                row_idx = student_row_map[student_id]
                # Pad row if needed
                while len(rows[row_idx]) <= date_col_index:
                    rows[row_idx].append("")
                
                rows[row_idx][0] = student_id  # s_id
                rows[row_idx][1] = student_name  # student_name
                rows[row_idx][date_col_index] = status_char
                print(f"  ✓ Updated {student_id} ({student_name}): {status_char}")
            else:
                # New student row
                new_row = [""] * (date_col_index + 1)
                new_row[0] = student_id  # s_id
                new_row[1] = student_name  # student_name
                new_row[date_col_index] = status_char
                rows.append(new_row)
                student_row_map[student_id] = len(rows) - 1
                print(f"  ✓ Added new student: {student_id} ({student_name}) with {status_char}")
        
        # Step 6: Write entire updated matrix back to sheet
        sheets.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range="Sheet1!A1",
            valueInputOption="RAW",
            body={"values": rows}
        ).execute()
        
        print(f"✓ Synced {len(records)} attendance records for {date}")
        return jsonify({"success": True}), 200
        
    except Exception as e:
        print(f"Sync error: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ============================================
# RUN APPLICATION
# ============================================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3001))
    print(f"🚀 Starting Flask server on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=True)
