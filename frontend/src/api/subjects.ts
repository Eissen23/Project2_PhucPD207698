import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types/auth'
import type {
  Subject,
  SubjectCreatePayload,
  TeacherSubject,
  TeacherSubjectCreatePayload,
} from '@/types/domain'

export const subjectsApi = {
  async listSubjects(): Promise<ApiResponse<Subject[]>> {
    const { data } = await apiClient.get<ApiResponse<Subject[]>>('/teacher_subjects/subjects')
    return data
  },

  async createSubject(payload: SubjectCreatePayload): Promise<ApiResponse<Subject>> {
    const { data } = await apiClient.post<ApiResponse<Subject>>(
      '/teacher_subjects/subjects',
      payload,
    )
    return data
  },

  async listTeacherSubjects(): Promise<ApiResponse<TeacherSubject[]>> {
    const { data } = await apiClient.get<ApiResponse<TeacherSubject[]>>('/teacher_subjects/')
    return data
  },

  async assignTeacherSubject(
    payload: TeacherSubjectCreatePayload,
  ): Promise<ApiResponse<TeacherSubject>> {
    const { data } = await apiClient.post<ApiResponse<TeacherSubject>>(
      '/teacher_subjects/',
      payload,
    )
    return data
  },
}
