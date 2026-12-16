import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types/auth'
import type {
  Meeting,
  MeetingCreatePayload,
  Report,
  ReportCreatePayload,
  ReportUpdatePayload,
} from '@/types/domain'

export const meetingsApi = {
  async listMeetings(studentGroupId?: number): Promise<ApiResponse<Meeting[]>> {
    const { data } = await apiClient.get<ApiResponse<Meeting[]>>('/meetings/', {
      params: studentGroupId ? { student_group: studentGroupId } : undefined,
    })
    return data
  },

  async createMeeting(payload: MeetingCreatePayload): Promise<ApiResponse<Meeting>> {
    const { data } = await apiClient.post<ApiResponse<Meeting>>('/meetings/', payload)
    return data
  },

  async listReports(meetingId?: number): Promise<ApiResponse<Report[]>> {
    const { data } = await apiClient.get<ApiResponse<Report[]>>('/meetings/reports', {
      params: meetingId ? { meeting: meetingId } : undefined,
    })
    return data
  },

  async createReport(payload: ReportCreatePayload): Promise<ApiResponse<Report>> {
    const { data } = await apiClient.post<ApiResponse<Report>>('/meetings/reports', payload)
    return data
  },

  async updateReport(payload: ReportUpdatePayload): Promise<ApiResponse<Report>> {
    const { data } = await apiClient.put<ApiResponse<Report>>('/meetings/reports', payload)
    return data
  },
}
