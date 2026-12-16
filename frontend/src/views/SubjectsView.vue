<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import Dialog from '@/components/ui/Dialog.vue'
import Input from '@/components/ui/Input.vue'
import Select from '@/components/ui/Select.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import { subjectsApi } from '@/api/subjects'
import AppLayout from '@/layouts/AppLayout.vue'
import { usePermission } from '@/permissions'
import type { Subject, TeacherSubject } from '@/types/domain'

const { toast } = useToast()
const { can } = usePermission()

const subjects = ref<Subject[]>([])
const teacherSubjects = ref<TeacherSubject[]>([])
const loadingSubjects = ref(false)
const loadingTeacherSubjects = ref(false)

// Create Subject dialog
const showSubjectDialog = ref(false)
const creatingSubject = ref(false)
const newSubjectName = ref('')

// Assign TeacherSubject dialog
const showAssignDialog = ref(false)
const assigning = ref(false)
const selectedSubjectId = ref<string>('')

async function loadSubjects() {
  loadingSubjects.value = true
  try {
    const res = await subjectsApi.listSubjects()
    subjects.value = res.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Failed to load subjects',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingSubjects.value = false
  }
}

async function loadTeacherSubjects() {
  if (!can('teacher-subjects:view')) return
  loadingTeacherSubjects.value = true
  try {
    const res = await subjectsApi.listTeacherSubjects()
    teacherSubjects.value = res.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Failed to load teacher subjects',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingTeacherSubjects.value = false
  }
}

async function handleCreateSubject() {
  creatingSubject.value = true
  try {
    const res = await subjectsApi.createSubject({ name: newSubjectName.value.trim() })
    toast({
      variant: 'success',
      title: 'Subject Created',
      description: res.message ?? 'Subject created successfully.',
    })
    showSubjectDialog.value = false
    newSubjectName.value = ''
    await loadSubjects()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Create Subject Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    creatingSubject.value = false
  }
}

async function handleAssignSubject() {
  if (!selectedSubjectId.value) return
  assigning.value = true
  try {
    const res = await subjectsApi.assignTeacherSubject({ subject: Number(selectedSubjectId.value) })
    toast({
      variant: 'success',
      title: 'Subject Assigned',
      description: res.message ?? 'Teacher subject assigned.',
    })
    showAssignDialog.value = false
    selectedSubjectId.value = ''
    await loadTeacherSubjects()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Assignment Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    assigning.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadSubjects(), loadTeacherSubjects()])
})
</script>

<template>
  <AppLayout>
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Subjects</h1>
      <p class="text-sm text-muted-foreground">
        Endpoints: <code>/teacher_subjects/subjects</code> &amp; <code>/teacher_subjects/</code>
      </p>
    </div>

    <div class="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader class="flex-row items-center justify-between space-y-0">
          <CardTitle>All Subjects</CardTitle>
          <div class="flex items-center gap-2">
            <Button variant="outline" size="sm" :loading="loadingSubjects" @click="loadSubjects">
              Refresh
            </Button>
            <Button v-permission="'subjects:create'" size="sm" @click="showSubjectDialog = true">
              New Subject
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">ID</th>
                  <th class="px-4 py-2.5 font-medium">Name</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="subjects.length === 0">
                  <td colspan="2" class="px-4 py-6 text-center text-muted-foreground">
                    {{ loadingSubjects ? 'Loading subjects...' : 'No subjects found.' }}
                  </td>
                </tr>
                <tr
                  v-for="s in subjects"
                  :key="s.id"
                  class="border-b last:border-0 hover:bg-muted/30"
                >
                  <td class="px-4 py-2.5">{{ s.id }}</td>
                  <td class="px-4 py-2.5">{{ s.name }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      <Card v-permission="'teacher-subjects:view'">
        <CardHeader class="flex-row items-center justify-between space-y-0">
          <CardTitle>My Teaching Subjects</CardTitle>
          <div class="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              :loading="loadingTeacherSubjects"
              @click="loadTeacherSubjects"
            >
              Refresh
            </Button>
            <Button
              v-permission="'teacher-subjects:create'"
              size="sm"
              @click="showAssignDialog = true"
            >
              Assign Subject
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <div class="overflow-x-auto rounded-md border">
            <table class="w-full text-sm">
              <thead class="border-b bg-muted/50 text-left">
                <tr>
                  <th class="px-4 py-2.5 font-medium">ID</th>
                  <th class="px-4 py-2.5 font-medium">Subject</th>
                  <th class="px-4 py-2.5 font-medium">Subject ID</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="teacherSubjects.length === 0">
                  <td colspan="3" class="px-4 py-6 text-center text-muted-foreground">
                    {{
                      loadingTeacherSubjects
                        ? 'Loading assignments...'
                        : 'No assigned subjects yet.'
                    }}
                  </td>
                </tr>
                <tr
                  v-for="ts in teacherSubjects"
                  :key="ts.id"
                  class="border-b last:border-0 hover:bg-muted/30"
                >
                  <td class="px-4 py-2.5">{{ ts.id }}</td>
                  <td class="px-4 py-2.5">{{ ts.subject_name ?? '—' }}</td>
                  <td class="px-4 py-2.5">{{ ts.subject ?? '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>

    <Dialog v-model:open="showSubjectDialog" title="Create Subject">
      <form class="space-y-4" @submit.prevent="handleCreateSubject">
        <div class="space-y-1.5">
          <label for="subj-name" class="text-sm font-medium">Subject Name (max 20 chars)</label>
          <Input id="subj-name" v-model="newSubjectName" maxlength="20" placeholder="IT4040" required />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showSubjectDialog = false">
            Cancel
          </Button>
          <Button type="submit" :loading="creatingSubject">Create</Button>
        </div>
      </form>
    </Dialog>

    <Dialog v-model:open="showAssignDialog" title="Assign Subject to Me">
      <form class="space-y-4" @submit.prevent="handleAssignSubject">
        <div class="space-y-1.5">
          <label for="assign-subj" class="text-sm font-medium">Subject</label>
          <Select id="assign-subj" v-model="selectedSubjectId" required>
            <option value="" disabled>Select a subject</option>
            <option v-for="s in subjects" :key="s.id" :value="String(s.id)">
              {{ s.name }}
            </option>
          </Select>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showAssignDialog = false">Cancel</Button>
          <Button type="submit" :disabled="!selectedSubjectId" :loading="assigning">Assign</Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
