<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardDescription from '@/components/ui/CardDescription.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import Dialog from '@/components/ui/Dialog.vue'
import Input from '@/components/ui/Input.vue'
import Select from '@/components/ui/Select.vue'
import Textarea from '@/components/ui/Textarea.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import { groupsApi } from '@/api/groups'
import { subjectsApi } from '@/api/subjects'
import AppLayout from '@/layouts/AppLayout.vue'
import { usePermission } from '@/permissions'
import type {
  GroupMember,
  ProjectTask,
  StudentGroup,
  StudentGroupStatus,
  TeacherSubject,
} from '@/types/domain'

const { toast } = useToast()
const { can } = usePermission()

const groups = ref<StudentGroup[]>([])
const teacherSubjects = ref<TeacherSubject[]>([])
const members = ref<GroupMember[]>([])
const tasks = ref<ProjectTask[]>([])

const loadingGroups = ref(false)
const loadingMembers = ref(false)
const loadingTasks = ref(false)

const selectedGroup = ref<StudentGroup | null>(null)
const activeTab = ref<'members' | 'tasks'>('members')

// Group lookup by ID (GET /groups/?group_id=...)
const lookupGroupId = ref('')

// Create Group dialog
const showGroupDialog = ref(false)
const creatingGroup = ref(false)
const newGroupTitle = ref('')
const newGroupDescription = ref('')
const newGroupTerm = ref('20251')
const newGroupStatus = ref<StudentGroupStatus>('AT')
const newGroupTags = ref('Basic projects')
const newGroupTeacherSubject = ref('')

// Add Group Member dialog
const showMemberDialog = ref(false)
const addingMember = ref(false)
const memberStudentId = ref('')

// Create / Edit Task dialog
const showTaskDialog = ref(false)
const savingTask = ref(false)
const editingTaskId = ref<number | null>(null)
const taskName = ref('')
const taskDescription = ref('')
const taskParentId = ref('')
const taskAssigneeId = ref('')
const taskReferenceUrl = ref('')

const statusVariant = (status: StudentGroupStatus | null) => {
  if (status === 'AT') return 'success'
  if (status === 'FG') return 'info'
  return 'destructive'
}

const taskParentOptions = computed(() =>
  tasks.value.filter((t) => t.id !== editingTaskId.value),
)

async function loadGroups() {
  loadingGroups.value = true
  try {
    const res = await groupsApi.listGroups()
    groups.value = res.data ?? []
    if (!selectedGroup.value && groups.value.length > 0) {
      selectedGroup.value = groups.value[0]
    }
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Failed to load groups',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingGroups.value = false
  }
}

async function handleLookupGroup() {
  const id = Number(lookupGroupId.value)
  if (!id) {
    await loadGroups()
    return
  }
  loadingGroups.value = true
  try {
    const res = await groupsApi.getGroup(id)
    selectedGroup.value = res.data
    toast({
      variant: 'info',
      title: 'Group Loaded',
      description: `Selected group #${res.data.id}: ${res.data.project_title}`,
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Group Lookup Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingGroups.value = false
  }
}

async function loadTeacherSubjects() {
  if (!can('teacher-subjects:view')) return
  try {
    const res = await subjectsApi.listTeacherSubjects()
    teacherSubjects.value = res.data ?? []
  } catch {
    // Non-blocking if teacher profile is missing
  }
}

async function loadGroupDetails(groupId: number) {
  loadingMembers.value = true
  loadingTasks.value = true
  try {
    const [membersRes, tasksRes] = await Promise.all([
      groupsApi.listGroupMembers(groupId),
      groupsApi.listTasks(groupId),
    ])
    members.value = membersRes.data ?? []
    tasks.value = tasksRes.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Failed to load group details',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingMembers.value = false
    loadingTasks.value = false
  }
}

watch(selectedGroup, (group) => {
  if (group) {
    void loadGroupDetails(group.id)
  } else {
    members.value = []
    tasks.value = []
  }
})

async function handleCreateGroup() {
  creatingGroup.value = true
  try {
    const parsedTags = newGroupTags.value
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean)

    const res = await groupsApi.createGroup({
      project_title: newGroupTitle.value.trim(),
      description: newGroupDescription.value.trim() || null,
      term: Number(newGroupTerm.value),
      status: newGroupStatus.value,
      tags: parsedTags.length > 0 ? parsedTags : ['Basic projects'],
      teacher_subject: newGroupTeacherSubject.value ? Number(newGroupTeacherSubject.value) : null,
    })
    toast({
      variant: 'success',
      title: 'Group Created',
      description: res.message ?? 'Successfully added student group.',
    })
    showGroupDialog.value = false
    newGroupTitle.value = ''
    newGroupDescription.value = ''
    await loadGroups()
    selectedGroup.value = res.data
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Create Group Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    creatingGroup.value = false
  }
}

async function handleAddMember() {
  if (!selectedGroup.value || !memberStudentId.value) return
  addingMember.value = true
  try {
    const res = await groupsApi.addGroupMember({
      group: selectedGroup.value.id,
      student: Number(memberStudentId.value),
    })
    toast({
      variant: 'success',
      title: 'Group Member',
      description: res.message ?? 'Member added to group.',
    })
    showMemberDialog.value = false
    memberStudentId.value = ''
    await loadGroupDetails(selectedGroup.value.id)
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Add Member Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    addingMember.value = false
  }
}

function openCreateTask() {
  editingTaskId.value = null
  taskName.value = ''
  taskDescription.value = ''
  taskParentId.value = ''
  taskAssigneeId.value = ''
  taskReferenceUrl.value = ''
  showTaskDialog.value = true
}

function openEditTask(task: ProjectTask) {
  editingTaskId.value = task.id
  taskName.value = task.name
  taskDescription.value = task.description ?? ''
  taskParentId.value = task.parent ? String(task.parent) : ''
  taskAssigneeId.value = task.assignee ? String(task.assignee) : ''
  taskReferenceUrl.value = task.reference_url ?? ''
  showTaskDialog.value = true
}

async function handleSaveTask() {
  if (!selectedGroup.value) return
  savingTask.value = true
  try {
    const parent = taskParentId.value ? Number(taskParentId.value) : null
    const assignee = taskAssigneeId.value ? Number(taskAssigneeId.value) : null
    const reference_url = taskReferenceUrl.value.trim() || null

    if (editingTaskId.value !== null) {
      const res = await groupsApi.updateTask({
        id: editingTaskId.value,
        name: taskName.value.trim(),
        description: taskDescription.value.trim() || null,
        parent,
        assignee,
        reference_url,
      })
      toast({
        variant: 'success',
        title: 'Task Updated',
        description: res.message ?? 'Task updated successfully.',
      })
    } else {
      const res = await groupsApi.createTask({
        name: taskName.value.trim(),
        description: taskDescription.value.trim() || null,
        parent,
        student_group: selectedGroup.value.id,
        assignee,
        reference_url,
      })
      toast({
        variant: 'success',
        title: 'Task Created',
        description: res.message ?? 'Task created successfully.',
      })
    }
    showTaskDialog.value = false
    await loadGroupDetails(selectedGroup.value.id)
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Task Save Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    savingTask.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadGroups(), loadTeacherSubjects()])
})
</script>

<template>
  <AppLayout>
    <div class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Groups &amp; Project Tasks</h1>
        <p class="text-sm text-muted-foreground">
          Endpoints: <code>/groups/</code>, <code>/groups/member</code>,
          <code>/groups/tasks</code>
        </p>
      </div>
      <div class="flex items-center gap-2">
        <Input
          v-model="lookupGroupId"
          type="number"
          min="1"
          placeholder="Group ID"
          class="w-28"
        />
        <Button variant="outline" size="sm" @click="handleLookupGroup">Find</Button>
        <Button v-permission="'groups:create'" size="sm" @click="showGroupDialog = true">
          New Group
        </Button>
      </div>
    </div>

    <Card>
      <CardHeader class="flex-row items-center justify-between space-y-0">
        <CardTitle>Student Groups</CardTitle>
        <Button variant="outline" size="sm" :loading="loadingGroups" @click="loadGroups">
          Refresh
        </Button>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">ID</th>
                <th class="px-4 py-2.5 font-medium">Project Title</th>
                <th class="px-4 py-2.5 font-medium">Term</th>
                <th class="px-4 py-2.5 font-medium">Status</th>
                <th class="px-4 py-2.5 font-medium">Tags</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="groups.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingGroups ? 'Loading groups...' : 'No groups found.' }}
                </td>
              </tr>
              <tr
                v-for="g in groups"
                :key="g.id"
                class="border-b last:border-0 cursor-pointer transition-colors"
                :class="selectedGroup?.id === g.id ? 'bg-accent' : 'hover:bg-muted/30'"
                @click="selectedGroup = g"
              >
                <td class="px-4 py-2.5">{{ g.id }}</td>
                <td class="px-4 py-2.5 font-medium">{{ g.project_title }}</td>
                <td class="px-4 py-2.5">{{ g.term }}</td>
                <td class="px-4 py-2.5">
                  <Badge :variant="statusVariant(g.status)">{{ g.status || '—' }}</Badge>
                </td>
                <td class="px-4 py-2.5">
                  <div class="flex flex-wrap gap-1">
                    <Badge v-for="tag in g.tags" :key="tag" variant="secondary">{{ tag }}</Badge>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>

    <Card v-if="selectedGroup">
      <CardHeader class="flex-row flex-wrap items-center justify-between gap-4 space-y-0">
        <div>
          <CardTitle>Group #{{ selectedGroup.id }}: {{ selectedGroup.project_title }}</CardTitle>
          <CardDescription>{{ selectedGroup.description || 'No description' }}</CardDescription>
        </div>

        <div class="inline-flex rounded-lg border bg-muted p-1">
          <button
            type="button"
            class="rounded-md px-3 py-1 text-xs font-medium transition-colors cursor-pointer"
            :class="
              activeTab === 'members'
                ? 'bg-background text-foreground shadow-xs'
                : 'text-muted-foreground hover:text-foreground'
            "
            @click="activeTab = 'members'"
          >
            Members
          </button>
          <button
            type="button"
            class="rounded-md px-3 py-1 text-xs font-medium transition-colors cursor-pointer"
            :class="
              activeTab === 'tasks'
                ? 'bg-background text-foreground shadow-xs'
                : 'text-muted-foreground hover:text-foreground'
            "
            @click="activeTab = 'tasks'"
          >
            Project Tasks
          </button>
        </div>
      </CardHeader>

      <CardContent>
        <div v-if="activeTab === 'members'" class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold">Members in Group</span>
            <Button
              v-permission="'group-members:add'"
              size="sm"
              @click="showMemberDialog = true"
            >
              Add Member
            </Button>
          </div>

          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">Membership ID</th>
                  <th class="px-4 py-2.5 font-medium">Student ID</th>
                  <th class="px-4 py-2.5 font-medium">Group ID</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="members.length === 0">
                  <td colspan="3" class="px-4 py-6 text-center text-muted-foreground">
                    {{ loadingMembers ? 'Loading members...' : 'No members in this group yet.' }}
                  </td>
                </tr>
                <tr
                  v-for="m in members"
                  :key="m.id"
                  class="border-b last:border-0 hover:bg-muted/30"
                >
                  <td class="px-4 py-2.5">{{ m.id }}</td>
                  <td class="px-4 py-2.5">{{ m.student }}</td>
                  <td class="px-4 py-2.5">{{ m.group }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div v-else class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold">Project Tasks</span>
            <Button v-permission="'tasks:create'" size="sm" @click="openCreateTask">
              New Task
            </Button>
          </div>

          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">ID</th>
                  <th class="px-4 py-2.5 font-medium">Task Name</th>
                  <th class="px-4 py-2.5 font-medium">Description</th>
                  <th class="px-4 py-2.5 font-medium">Assignee</th>
                  <th class="px-4 py-2.5 font-medium">Parent</th>
                  <th class="px-4 py-2.5 font-medium">Reference</th>
                  <th class="px-4 py-2.5 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="tasks.length === 0">
                  <td colspan="7" class="px-4 py-6 text-center text-muted-foreground">
                    {{ loadingTasks ? 'Loading tasks...' : 'No tasks for this group yet.' }}
                  </td>
                </tr>
                <tr
                  v-for="t in tasks"
                  :key="t.id"
                  class="border-b last:border-0 hover:bg-muted/30"
                >
                  <td class="px-4 py-2.5">{{ t.id }}</td>
                  <td class="px-4 py-2.5 font-medium">{{ t.name }}</td>
                  <td class="px-4 py-2.5">{{ t.description || '—' }}</td>
                  <td class="px-4 py-2.5">{{ t.assignee ?? '—' }}</td>
                  <td class="px-4 py-2.5">{{ t.parent ?? '—' }}</td>
                  <td class="px-4 py-2.5">
                    <a
                      v-if="t.reference_url"
                      :href="t.reference_url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="font-medium underline"
                    >
                      Link
                    </a>
                    <span v-else>—</span>
                  </td>
                  <td class="px-4 py-2.5">
                    <Button
                      v-permission="'tasks:update'"
                      variant="outline"
                      size="sm"
                      @click="openEditTask(t)"
                    >
                      Edit
                    </Button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </CardContent>
    </Card>

    <Dialog v-model:open="showGroupDialog" title="Create Student Group">
      <form class="space-y-4" @submit.prevent="handleCreateGroup">
        <div class="space-y-1.5">
          <label for="grp-title" class="text-sm font-medium">Project Title</label>
          <Input id="grp-title" v-model="newGroupTitle" required />
        </div>
        <div class="space-y-1.5">
          <label for="grp-desc" class="text-sm font-medium">Description</label>
          <Textarea id="grp-desc" v-model="newGroupDescription" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="grp-term" class="text-sm font-medium">Term</label>
            <Input id="grp-term" v-model="newGroupTerm" type="number" min="1" required />
          </div>
          <div class="space-y-1.5">
            <label for="grp-status" class="text-sm font-medium">Status</label>
            <Select id="grp-status" v-model="newGroupStatus">
              <option value="AT">Active (AT)</option>
              <option value="FG">Finished (FG)</option>
              <option value="DF">Disqualified (DF)</option>
            </Select>
          </div>
        </div>
        <div class="space-y-1.5">
          <label for="grp-tags" class="text-sm font-medium">Tags (comma-separated)</label>
          <Input id="grp-tags" v-model="newGroupTags" />
        </div>
        <div class="space-y-1.5">
          <label for="grp-ts" class="text-sm font-medium">Teacher Subject (optional)</label>
          <Select id="grp-ts" v-model="newGroupTeacherSubject">
            <option value="">None</option>
            <option v-for="ts in teacherSubjects" :key="ts.id" :value="String(ts.id)">
              {{ ts.subject_name ?? 'Subject' }} (#{{ ts.id }})
            </option>
          </Select>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showGroupDialog = false">Cancel</Button>
          <Button type="submit" :loading="creatingGroup">Create Group</Button>
        </div>
      </form>
    </Dialog>

    <Dialog v-model:open="showMemberDialog" title="Add Group Member">
      <form class="space-y-4" @submit.prevent="handleAddMember">
        <div class="space-y-1.5">
          <label for="mem-student" class="text-sm font-medium">Student ID</label>
          <Input id="mem-student" v-model="memberStudentId" type="number" min="1" required />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showMemberDialog = false">Cancel</Button>
          <Button type="submit" :disabled="!memberStudentId" :loading="addingMember">
            Add Member
          </Button>
        </div>
      </form>
    </Dialog>

    <Dialog
      v-model:open="showTaskDialog"
      :title="editingTaskId !== null ? 'Edit Project Task' : 'Create Project Task'"
    >
      <form class="space-y-4" @submit.prevent="handleSaveTask">
        <div class="space-y-1.5">
          <label for="task-name" class="text-sm font-medium">Task Name</label>
          <Input id="task-name" v-model="taskName" maxlength="100" required />
        </div>
        <div class="space-y-1.5">
          <label for="task-desc" class="text-sm font-medium">Description</label>
          <Textarea id="task-desc" v-model="taskDescription" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="task-parent" class="text-sm font-medium">Parent Task (optional)</label>
            <Select id="task-parent" v-model="taskParentId">
              <option value="">None</option>
              <option v-for="t in taskParentOptions" :key="t.id" :value="String(t.id)">
                {{ t.name }}
              </option>
            </Select>
          </div>
          <div class="space-y-1.5">
            <label for="task-assignee" class="text-sm font-medium">
              Assignee Student ID (optional)
            </label>
            <Input id="task-assignee" v-model="taskAssigneeId" type="number" min="1" />
          </div>
        </div>
        <div class="space-y-1.5">
          <label for="task-url" class="text-sm font-medium">Reference URL (optional)</label>
          <Input id="task-url" v-model="taskReferenceUrl" type="url" />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showTaskDialog = false">Cancel</Button>
          <Button type="submit" :loading="savingTask">
            {{ editingTaskId !== null ? 'Save Changes' : 'Create Task' }}
          </Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
