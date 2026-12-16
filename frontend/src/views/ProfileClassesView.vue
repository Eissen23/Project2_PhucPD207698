<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import Alert from '@/components/ui/Alert.vue'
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
import { useToast } from '@/components/ui/toast'
import { authApi } from '@/api/auth'
import { extractApiErrorMessage } from '@/api/client'
import AppLayout from '@/layouts/AppLayout.vue'
import { usePermission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'
import type { StudentClass, StudentDetail, TeacherDetail, TeacherStatusCode } from '@/types/auth'

const { toast } = useToast()
const auth = useAuthStore()
const { isTeacher, hasProfile, can } = usePermission()

const classes = ref<StudentClass[]>([])
const loadingClasses = ref(false)
const savingProfile = ref(false)

// Student profile form
const phone = ref('')
const selectedClassId = ref<string>('')

// Teacher profile form
const institute = ref('')
const joinedSince = ref('')
const teacherStatus = ref<TeacherStatusCode>('ATV')

// Create class dialog
const showClassDialog = ref(false)
const creatingClass = ref(false)
const newMajor = ref('')
const newGeneration = ref<string>('65')
const newIntakeYear = ref<string>('2020')
const newGraduationYear = ref<string>('2025')

const teacherDetail = computed(() =>
  isTeacher.value && hasProfile.value ? (auth.detail as TeacherDetail) : null,
)
const studentDetail = computed(() =>
  !isTeacher.value && hasProfile.value ? (auth.detail as StudentDetail) : null,
)

async function loadClasses() {
  loadingClasses.value = true
  try {
    const res = await authApi.listClasses()
    classes.value = res.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Failed to load classes',
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingClasses.value = false
  }
}

async function handleCreateProfile() {
  savingProfile.value = true
  try {
    if (isTeacher.value) {
      await auth.createProfile({
        institute: institute.value,
        joined_since: joinedSince.value,
        status: teacherStatus.value,
      })
    } else {
      await auth.createProfile({
        phone: phone.value,
        student_class: selectedClassId.value ? Number(selectedClassId.value) : null,
      })
    }
    toast({
      variant: 'success',
      title: 'Profile Created',
      description: 'Your profile has been saved via /auth/user/info.',
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Profile Error',
      description: extractApiErrorMessage(err),
    })
  } finally {
    savingProfile.value = false
  }
}

async function handleCreateClass() {
  creatingClass.value = true
  try {
    const res = await authApi.createClass({
      major: newMajor.value.trim() || null,
      generation: Number(newGeneration.value),
      intake_year: Number(newIntakeYear.value),
      graduation_year: Number(newGraduationYear.value),
    })
    toast({
      variant: 'success',
      title: 'Class Created',
      description: res.message ?? 'Student class created successfully.',
    })
    showClassDialog.value = false
    newMajor.value = ''
    await loadClasses()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Create Class Failed',
      description: extractApiErrorMessage(err),
    })
  } finally {
    creatingClass.value = false
  }
}

onMounted(loadClasses)
</script>

<template>
  <AppLayout>
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Profile &amp; Student Classes</h1>
      <p class="text-sm text-muted-foreground">
        Endpoints: <code>/auth/user/me</code>, <code>/auth/user/info</code>,
        <code>/auth/user/classes</code>
      </p>
    </div>

    <div class="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Current User Profile</CardTitle>
        </CardHeader>
        <CardContent v-if="auth.user" class="space-y-3 text-sm">
          <div><span class="font-semibold">ID:</span> {{ auth.user.id }}</div>
          <div><span class="font-semibold">Full Name:</span> {{ auth.user.full_name }}</div>
          <div><span class="font-semibold">Email:</span> {{ auth.user.email }}</div>
          <div class="flex items-center gap-2">
            <span class="font-semibold">Role:</span>
            <Badge :variant="isTeacher ? 'info' : 'success'">
              {{ isTeacher ? 'Teacher' : 'Student' }}
            </Badge>
          </div>

          <template v-if="teacherDetail">
            <div><span class="font-semibold">Teacher ID:</span> {{ teacherDetail.id }}</div>
            <div>
              <span class="font-semibold">Institute:</span> {{ teacherDetail.institute ?? '—' }}
            </div>
            <div>
              <span class="font-semibold">Joined Since:</span>
              {{ teacherDetail.joined_since ?? '—' }}
            </div>
            <div><span class="font-semibold">Status:</span> {{ teacherDetail.status ?? '—' }}</div>
          </template>

          <template v-else-if="studentDetail">
            <div><span class="font-semibold">Student ID:</span> {{ studentDetail.id }}</div>
            <div><span class="font-semibold">Phone:</span> {{ studentDetail.phone ?? '—' }}</div>
            <div>
              <span class="font-semibold">Class ID:</span>
              {{ studentDetail.student_class ?? '—' }}
            </div>
          </template>

          <Alert v-else variant="info">
            No profile record exists yet. Complete the form to create one.
          </Alert>
        </CardContent>
      </Card>

      <Card v-if="can('profile:create')">
        <CardHeader>
          <CardTitle>Complete {{ isTeacher ? 'Teacher' : 'Student' }} Profile</CardTitle>
          <CardDescription>POST /auth/user/info</CardDescription>
        </CardHeader>
        <CardContent>
          <form class="space-y-4" @submit.prevent="handleCreateProfile">
            <template v-if="isTeacher">
              <div class="space-y-1.5">
                <label for="prof-institute" class="text-sm font-medium">Institute</label>
                <Input
                  id="prof-institute"
                  v-model="institute"
                  placeholder="School of Information Technology"
                  required
                />
              </div>

              <div class="space-y-1.5">
                <label for="prof-joined" class="text-sm font-medium">Joined Since</label>
                <Input id="prof-joined" v-model="joinedSince" type="date" required />
              </div>

              <div class="space-y-1.5">
                <label for="prof-status" class="text-sm font-medium">Status</label>
                <Select id="prof-status" v-model="teacherStatus">
                  <option value="ATV">Active (ATV)</option>
                  <option value="INA">Inactive (INA)</option>
                  <option value="ABS">Excused Absence (ABS)</option>
                </Select>
              </div>
            </template>

            <template v-else>
              <div class="space-y-1.5">
                <label for="prof-phone" class="text-sm font-medium">Phone (max 10 chars)</label>
                <Input
                  id="prof-phone"
                  v-model="phone"
                  maxlength="10"
                  placeholder="0912345678"
                  required
                />
              </div>

              <div class="space-y-1.5">
                <label for="prof-class" class="text-sm font-medium">
                  Student Class (optional)
                </label>
                <Select id="prof-class" v-model="selectedClassId">
                  <option value="">None</option>
                  <option v-for="c in classes" :key="c.id" :value="String(c.id)">
                    {{ c.major || 'General' }} - K{{ c.generation }} ({{ c.intake_year }}-{{
                      c.graduation_year
                    }})
                  </option>
                </Select>
              </div>
            </template>

            <Button type="submit" :loading="savingProfile">Save Profile</Button>
          </form>
        </CardContent>
      </Card>
    </div>

    <Card>
      <CardHeader class="flex-row items-center justify-between space-y-0">
        <CardTitle>Student Classes</CardTitle>
        <div class="flex items-center gap-2">
          <Button variant="outline" size="sm" :loading="loadingClasses" @click="loadClasses">
            Refresh
          </Button>
          <Button v-permission="'classes:create'" size="sm" @click="showClassDialog = true">
            New Class
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">ID</th>
                <th class="px-4 py-2.5 font-medium">Major</th>
                <th class="px-4 py-2.5 font-medium">Generation</th>
                <th class="px-4 py-2.5 font-medium">Intake Year</th>
                <th class="px-4 py-2.5 font-medium">Graduation Year</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="classes.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingClasses ? 'Loading classes...' : 'No student classes found.' }}
                </td>
              </tr>
              <tr v-for="c in classes" :key="c.id" class="border-b last:border-0 hover:bg-muted/30">
                <td class="px-4 py-2.5">{{ c.id }}</td>
                <td class="px-4 py-2.5">{{ c.major || '—' }}</td>
                <td class="px-4 py-2.5">{{ c.generation }}</td>
                <td class="px-4 py-2.5">{{ c.intake_year }}</td>
                <td class="px-4 py-2.5">{{ c.graduation_year }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>

    <Dialog v-model:open="showClassDialog" title="Create Student Class">
      <form class="space-y-4" @submit.prevent="handleCreateClass">
        <div class="space-y-1.5">
          <label for="cls-major" class="text-sm font-medium">Major</label>
          <Input id="cls-major" v-model="newMajor" placeholder="Computer Science" />
        </div>
        <div class="space-y-1.5">
          <label for="cls-gen" class="text-sm font-medium">Generation</label>
          <Input id="cls-gen" v-model="newGeneration" type="number" min="1" required />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="cls-intake" class="text-sm font-medium">Intake Year</label>
            <Input id="cls-intake" v-model="newIntakeYear" type="number" min="1990" required />
          </div>
          <div class="space-y-1.5">
            <label for="cls-grad" class="text-sm font-medium">Graduation Year</label>
            <Input id="cls-grad" v-model="newGraduationYear" type="number" min="1990" required />
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showClassDialog = false">Cancel</Button>
          <Button type="submit" :loading="creatingClass">Create</Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
