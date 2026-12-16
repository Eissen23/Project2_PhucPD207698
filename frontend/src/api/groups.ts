import { apiClient } from '@/api/client'
import type { ApiResponse } from '@/types/auth'
import type {
  GroupMember,
  GroupMemberCreatePayload,
  ProjectTask,
  ProjectTaskCreatePayload,
  ProjectTaskPatchPayload,
  StudentGroup,
  StudentGroupCreatePayload,
} from '@/types/domain'

export const groupsApi = {
  async listGroups(): Promise<ApiResponse<StudentGroup[]>> {
    const { data } = await apiClient.get<ApiResponse<StudentGroup[]>>('/groups/')
    return data
  },

  async getGroup(groupId: number): Promise<ApiResponse<StudentGroup>> {
    const { data } = await apiClient.get<ApiResponse<StudentGroup>>('/groups/', {
      params: { group_id: groupId },
    })
    return data
  },

  async createGroup(payload: StudentGroupCreatePayload): Promise<ApiResponse<StudentGroup>> {
    const { data } = await apiClient.post<ApiResponse<StudentGroup>>('/groups/', payload)
    return data
  },

  async listGroupMembers(groupId?: number): Promise<ApiResponse<GroupMember[]>> {
    const { data } = await apiClient.get<ApiResponse<GroupMember[]>>('/groups/member', {
      params: groupId ? { group_id: groupId } : undefined,
    })
    return data
  },

  async addGroupMember(payload: GroupMemberCreatePayload): Promise<ApiResponse<GroupMember>> {
    const { data } = await apiClient.post<ApiResponse<GroupMember>>('/groups/member', payload)
    return data
  },

  async listTasks(studentGroupId?: number): Promise<ApiResponse<ProjectTask[]>> {
    const { data } = await apiClient.get<ApiResponse<ProjectTask[]>>('/groups/tasks', {
      params: studentGroupId ? { student_group: studentGroupId } : undefined,
    })
    return data
  },

  async createTask(payload: ProjectTaskCreatePayload): Promise<ApiResponse<ProjectTask>> {
    const { data } = await apiClient.post<ApiResponse<ProjectTask>>('/groups/tasks', payload)
    return data
  },

  async updateTask(payload: ProjectTaskPatchPayload): Promise<ApiResponse<ProjectTask>> {
    const { data } = await apiClient.patch<ApiResponse<ProjectTask>>('/groups/tasks', payload)
    return data
  },
}
