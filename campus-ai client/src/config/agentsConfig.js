/**
 * Per-agent configuration:
 *  - accent color, identity field, example prompts, context help text
 */
export const AGENTS_CONFIG = {
  student: {
    key: 'student',
    displayName: 'Student Agent',
    description: 'Helps students with profile, marks, GPA, attendance, fees, timetable, and assignments.',
    color: '#3b82f6',
    colorLight: '#eff6ff',
    emoji: '🎓',
    identityField: {
      label: 'Your Roll Number',
      key: 'roll_number',
      placeholder: 'e.g. CSE2201',
      type: 'text',
    },
    examplePrompts: [
      'What is my GPA?',
      'Show my attendance this semester',
      'List my upcoming assignments',
      'What are my pending fees?',
    ],
    contextHelp: `Identity field
  • roll_number — e.g. "CSE2201"  (or student_id if numeric)

Optional additional keys
  • subject_id — scope marks, attendance, or assignments to one subject`,
  },

  faculty: {
    key: 'faculty',
    displayName: 'Faculty Agent',
    description: 'Enter marks/attendance, create assignments, upload study material, and plan lessons.',
    color: '#14b8a6',
    colorLight: '#f0fdfa',
    emoji: '📚',
    identityField: {
      label: 'Your Faculty ID',
      key: 'faculty_id',
      placeholder: 'e.g. 42',
      type: 'number',
    },
    examplePrompts: [
      'Explain the Faculty Handbook',
      'What are the attendance guidelines?',
    ],
    contextHelp: `Identity field
  • faculty_id — numeric faculty ID

Common additional keys
  • student_id, subject_id
  • exam_type — internal1 | internal2 | midterm | final
  • marks_obtained, max_marks
  • status — present | absent
  • date — YYYY-MM-DD
  • title, description, due_date (YYYY-MM-DD)
  • file_path, subject_code, department_id`,
  },

  hod: {
    key: 'hod',
    displayName: 'HOD Agent',
    description: 'Manage department timetable, curriculum, faculty workload, and department reports.',
    color: '#8b5cf6',
    colorLight: '#f5f3ff',
    emoji: '🏛️',
    identityField: {
      label: 'Your Department ID',
      key: 'department_id',
      placeholder: 'e.g. 1',
      type: 'number',
    },
    examplePrompts: [
      'Show department timetable',
      'What is the faculty workload this semester?',
      'List curriculum for semester 5',
      'Generate a department report',
    ],
    contextHelp: `Common context keys
  • department_id, semester, day_of_week
  • period_number, start_time, end_time
  • subject_id, faculty_id, room
  • code (subject code), name (subject name), credits
  • title, body`,
  },

  tp: {
    key: 'tp',
    displayName: 'Training & Placement',
    description: 'Manage companies, placement drives, eligibility, interviews, results, and documents.',
    color: '#f97316',
    colorLight: '#fff7ed',
    emoji: '💼',
    identityField: null,
    examplePrompts: [
      'List upcoming placement drives',
      'Check eligibility for TCS drive',
    ],
    contextHelp: `Common context keys
  • company_id, role_title, package_lpa
  • drive_date (YYYY-MM-DD), registration_deadline (YYYY-MM-DD)
  • status, description
  • drive_id, student_id
  • round_name — aptitude | technical | hr
  • scheduled_at (ISO datetime)
  • interview_id
  • result — selected | pass | fail
  • document_type`,
  },

  admin: {
    key: 'admin',
    displayName: 'Admin Agent',
    description: 'Manage departments, students, faculty, fee structures, notices, and academic calendar.',
    color: '#64748b',
    colorLight: '#f8fafc',
    emoji: '⚙️',
    identityField: null,
    examplePrompts: [
      'List all departments',
    ],
    contextHelp: `Common context keys
  • code, name, email, phone
  • department_id, semester, year_of_admission
  • guardian_name, employee_code, designation, specialization
  • academic_year
  • tuition_fee, exam_fee, hostel_fee, library_fee, total_fee, due_date
  • title, body, event_type
  • start_date, end_date, description`,
  },

  director: {
    key: 'director',
    displayName: 'Director Agent',
    description: 'University-wide KPI dashboards, academic/placement/fee reports (read-only).',
    color: '#6366f1',
    colorLight: '#eef2ff',
    emoji: '📊',
    identityField: null,
    examplePrompts: [
      'Show me the KPI dashboard',
      'Placement performance report',
      'Fee collection report by department',
    ],
    contextHelp: `No context keys required.
All tools are read-only and university-wide:
  • KPI dashboards
  • Per-department breakdowns
  • Academic, placement, and fee reports`,
  },
};

export function getAgentConfig(key) {
  return AGENTS_CONFIG[key] || null;
}

export const AGENT_SCOPE_OPTIONS = [
  'student', 'faculty', 'hod', 'tp', 'admin', 'director', 'shared',
];
