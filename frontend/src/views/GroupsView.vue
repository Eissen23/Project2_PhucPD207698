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
import { useI18n } from '@/i18n'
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
const { t } = useI18n()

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
      title: t('groups.failedLoadGroups'),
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
      title: t('groups.groupLoaded'),
      description: t('groups.groupLoadedDesc', {
        id: res.data.id,
        title: res.data.project_title,
      }),
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('groups.groupLookupFailed'),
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
      title: t('groups.failedLoadDetails'),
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
      tags: parsedTags.length > 0 ? parsedTags : [t('groups.defaultTag')],
      teacher_subject: newGroupTeacherSubject.value ? Number(newGroupTeacherSubject.value) : null,
    })
    toast({
      variant: 'success',
      title: t('groups.groupCreated'),
      description: res.message ?? t('groups.groupCreatedDesc'),
    })
    showGroupDialog.value = false
    newGroupTitle.value = ''
    newGroupDescription.value = ''
    await loadGroups()
    selectedGroup.value = res.data
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('groups.createGroupFailed'),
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
      title: t('groups.groupMemberToast'),
      description: res.message ?? t('groups.memberAddedDesc'),
    })
    showMemberDialog.value = false
    memberStudentId.value = ''
    await loadGroupDetails(selectedGroup.value.id)
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('groups.addMemberFailed'),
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
        title: t('groups.taskUpdated'),
        description: res.message ?? t('groups.taskUpdatedDesc'),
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
        title: t('groups.taskCreated'),
        description: res.message ?? t('groups.taskCreatedDesc'),
      })
    }
    showTaskDialog.value = false
    await loadGroupDetails(selectedGroup.value.id)
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('groups.taskSaveFailed'),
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
        <h1 class="text-2xl font-bold tracking-tight">{{ t('groups.title') }}</h1>
        <p class="text-sm text-muted-foreground">
          {{ t('common.endpoints') }}: <code>/groups/</code>, <code>/groups/member</code>,
          <code>/groups/tasks</code>
        </p>
      </div>
      <div class="flex items-center gap-2">
        <Input
          v-model="lookupGroupId"
          type="number"
          min="1"
          :placeholder="t('groups.groupIdPlaceholder')"
          class="w-28"
        />
        <Button variant="outline" size="sm" @click="handleLookupGroup">
          {{ t('groups.find') }}
        </Button>
        <Button v-permission="'groups:create'" size="sm" @click="showGroupDialog = true">
          {{ t('groups.newGroup') }}
        </Button>
      </div>
    </div>

    <Card>
      <CardHeader class="flex-row items-center justify-between space-y-0">
        <CardTitle>{{ t('groups.studentGroups') }}</CardTitle>
        <Button variant="outline" size="sm" :loading="loadingGroups" @click="loadGroups">
          {{ t('common.refresh') }}
        </Button>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">{{ t('common.id') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('groups.projectTitle') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('groups.term') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('common.status') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('groups.tags') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="groups.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingGroups ? t('groups.loadingGroups') : t('groups.noGroupsFound') }}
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
          <CardTitle>
            {{
              t('groups.groupHeader', {
                id: selectedGroup.id,
                title: selectedGroup.project_title,
              })
            }}
          </CardTitle>
          <CardDescription>{{ selectedGroup.description || t('groups.noDescription') }}</CardDescription>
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
            {{ t('groups.members') }}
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
            {{ t('groups.projectTasks') }}
          </button>
        </div>
      </CardHeader>

      <CardContent>
        <div v-if="activeTab === 'members'" class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold">{{ t('groups.membersInGroup') }}</span>
            <Button
              v-permission="'group-members:add'"
              size="sm"
              @click="showMemberDialog = true"
            >
              {{ t('groups.addMember') }}
            </Button>
          </div>

          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.membershipId') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.studentId') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.groupId') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="members.length === 0">
                  <td colspan="3" class="px-4 py-6 text-center text-muted-foreground">
                    {{ loadingMembers ? t('groups.loadingMembers') : t('groups.noMembers') }}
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
            <span class="text-sm font-semibold">{{ t('groups.projectTasks') }}</span>
            <Button v-permission="'tasks:create'" size="sm" @click="openCreateTask">
              {{ t('groups.newTask') }}
            </Button>
          </div>

          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">{{ t('common.id') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.taskName') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('common.description') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.assignee') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.parent') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('groups.reference') }}</th>
                  <th class="px-4 py-2.5 font-medium">{{ t('common.actions') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="tasks.length === 0">
                  <td colspan="7" class="px-4 py-6 text-center text-muted-foreground">
                    {{ loadingTasks ? t('groups.loadingTasks') : t('groups.noTasks') }}
                  </td>
                </tr>
                <tr
                  v-for="task in tasks"
                  :key="task.id"
                  class="border-b last:border-0 hover:bg-muted/30"
                >
                  <td class="px-4 py-2.5">{{ task.id }}</td>
                  <td class="px-4 py-2.5 font-medium">{{ task.name }}</td>
                  <td class="px-4 py-2.5">{{ task.description || '—' }}</td>
                  <td class="px-4 py-2.5">{{ task.assignee ?? '—' }}</td>
                  <td class="px-4 py-2.5">{{ task.parent ?? '—' }}</td>
                  <td class="px-4 py-2.5">
                    <a
                      v-if="task.reference_url"
                      :href="task.reference_url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="font-medium underline"
                    >
                      {{ t('common.link') }}
                    </a>
                    <span v-else>—</span>
                  </td>
                  <td class="px-4 py-2.5">
                    <Button
                      v-permission="'tasks:update'"
                      variant="outline"
                      size="sm"
                      @click="openEditTask(task)"
                    >
                      {{ t('common.edit') }}
                    </Button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </CardContent>
    </Card>

    <Dialog v-model:open="showGroupDialog" :title="t('groups.createGroupTitle')">
      <form class="space-y-4" @submit.prevent="handleCreateGroup">
        <div class="space-y-1.5">
          <label for="grp-title" class="text-sm font-medium">{{ t('groups.projectTitle') }}</label>
          <Input id="grp-title" v-model="newGroupTitle" required />
        </div>
        <div class="space-y-1.5">
          <label for="grp-desc" class="text-sm font-medium">{{ t('common.description') }}</label>
          <Textarea id="grp-desc" v-model="newGroupDescription" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="grp-term" class="text-sm font-medium">{{ t('groups.term') }}</label>
            <Input id="grp-term" v-model="newGroupTerm" type="number" min="1" required />
          </div>
          <div class="space-y-1.5">
            <label for="grp-status" class="text-sm font-medium">{{ t('common.status') }}</label>
            <Select id="grp-status" v-model="newGroupStatus">
              <option value="AT">{{ t('status.group.AT') }}</option>
              <option value="FG">{{ t('status.group.FG') }}</option>
              <option value="DF">{{ t('status.group.DF') }}</option>
            </Select>
          </div>
        </div>
        <div class="space-y-1.5">
          <label for="grp-tags" class="text-sm font-medium">{{ t('groups.tagsLabel') }}</label>
          <Input id="grp-tags" v-model="newGroupTags" />
        </div>
        <div class="space-y-1.5">
          <label for="grp-ts" class="text-sm font-medium">{{
            t('groups.teacherSubjectLabel')
          }}</label>
          <Select id="grp-ts" v-model="newGroupTeacherSubject">
            <option value="">{{ t('common.none') }}</option>
            <option v-for="ts in teacherSubjects" :key="ts.id" :value="String(ts.id)">
              {{ ts.subject_name ?? t('groups.subjectFallback') }} (#{{ ts.id }})
            </option>
          </Select>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showGroupDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :loading="creatingGroup">{{ t('groups.createGroup') }}</Button>
        </div>
      </form>
    </Dialog>

    <Dialog v-model:open="showMemberDialog" :title="t('groups.addMemberTitle')">
      <form class="space-y-4" @submit.prevent="handleAddMember">
        <div class="space-y-1.5">
          <label for="mem-student" class="text-sm font-medium">{{ t('groups.studentId') }}</label>
          <Input id="mem-student" v-model="memberStudentId" type="number" min="1" required />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showMemberDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :disabled="!memberStudentId" :loading="addingMember">
            {{ t('groups.addMember') }}
          </Button>
        </div>
      </form>
    </Dialog>

    <Dialog
      v-model:open="showTaskDialog"
      :title="editingTaskId !== null ? t('groups.editTaskTitle') : t('groups.createTaskTitle')"
    >
      <form class="space-y-4" @submit.prevent="handleSaveTask">
        <div class="space-y-1.5">
          <label for="task-name" class="text-sm font-medium">{{ t('groups.taskName') }}</label>
          <Input id="task-name" v-model="taskName" maxlength="100" required />
        </div>
        <div class="space-y-1.5">
          <label for="task-desc" class="text-sm font-medium">{{ t('common.description') }}</label>
          <Textarea id="task-desc" v-model="taskDescription" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="task-parent" class="text-sm font-medium">{{
              t('groups.parentTaskLabel')
            }}</label>
            <Select id="task-parent" v-model="taskParentId">
              <option value="">{{ t('common.none') }}</option>
              <option v-for="pt in taskParentOptions" :key="pt.id" :value="String(pt.id)">
                {{ pt.name }}
              </option>
            </Select>
          </div>
          <div class="space-y-1.5">
            <label for="task-assignee" class="text-sm font-medium">
              {{ t('groups.assigneeIdLabel') }}
            </label>
            <Input id="task-assignee" v-model="taskAssigneeId" type="number" min="1" />
          </div>
        </div>
        <div class="space-y-1.5">
          <label for="task-url" class="text-sm font-medium">{{
            t('groups.referenceUrlLabel')
          }}</label>
          <Input id="task-url" v-model="taskReferenceUrl" type="url" />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showTaskDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :loading="savingTask">
            {{ editingTaskId !== null ? t('groups.saveChanges') : t('groups.createTask') }}
          </Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
