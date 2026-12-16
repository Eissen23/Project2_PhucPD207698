export interface Subject {
  id: number
  name: string | null
}

export interface SubjectCreatePayload {
  name: string
}

export interface TeacherSubject {
  id: number
  subject: number | null
  subject_name: string | null
  teacher: number | null
}

export interface TeacherSubjectCreatePayload {
  subject: number
}

export type StudentGroupStatus = 'AT' | 'FG' | 'DF'

export interface StudentGroup {
  id: number
  project_title: string
  description: string | null
  term: number
  status: StudentGroupStatus | null
  tags: string[]
  teacher_subject: number | null
}

export interface StudentGroupCreatePayload {
  project_title: string
  description?: string | null
  term: number
  status?: StudentGroupStatus
  tags?: string[]
  teacher_subject?: number | null
}

export interface GroupMember {
  id: number
  group: number
  student: number
}

export interface GroupMemberCreatePayload {
  group: number
  student: number
}

export interface ProjectTask {
  id: number
  name: string
  description: string | null
  parent: number | null
  student_group: number
  assignee: number | null
  reference_url: string | null
}

export interface ProjectTaskCreatePayload {
  name: string
  description?: string | null
  parent?: number | null
  student_group: number
  assignee?: number | null
  reference_url?: string | null
}

export interface ProjectTaskPatchPayload {
  id: number
  name?: string
  description?: string | null
  parent?: number | null
  student_group?: number
  assignee?: number | null
  reference_url?: string | null
}

export interface Meeting {
  id: number
  schedule_date: string | null
  student_group: number | null
  note: string | null
}

export interface MeetingCreatePayload {
  schedule_date: string
  student_group: number
  note?: string | null
}

export interface Report {
  id: number
  cloud_url: string | null
  report: string | null
  meeting: number | null
}

export interface ReportCreatePayload {
  cloud_url?: string | null
  report: string
  meeting: number
}

export interface ReportUpdatePayload {
  id: number
  cloud_url?: string | null
  report?: string
  meeting?: number
}
