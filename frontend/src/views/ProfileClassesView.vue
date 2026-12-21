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
import { useI18n } from '@/i18n'
import { usePermission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'
import type { StudentClass, StudentDetail, TeacherDetail, TeacherStatusCode } from '@/types/auth'

const { toast } = useToast()
const auth = useAuthStore()
const { isTeacher, hasProfile, can } = usePermission()
const { t } = useI18n()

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
      title: t('profile.failedLoadClasses'),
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
      title: t('profile.profileCreated'),
      description: t('profile.profileCreatedDesc'),
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('profile.profileError'),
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
      title: t('profile.classCreated'),
      description: res.message ?? t('profile.classCreatedDesc'),
    })
    showClassDialog.value = false
    newMajor.value = ''
    await loadClasses()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('profile.createClassFailed'),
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
      <h1 class="text-2xl font-bold tracking-tight">{{ t('profile.title') }}</h1>
      <p class="text-sm text-muted-foreground">
        {{ t('common.endpoints') }}: <code>/auth/user/me</code>, <code>/auth/user/info</code>,
        <code>/auth/user/classes</code>
      </p>
    </div>

    <div class="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>{{ t('profile.currentUserProfile') }}</CardTitle>
        </CardHeader>
        <CardContent v-if="auth.user" class="space-y-3 text-sm">
          <div><span class="font-semibold">{{ t('common.id') }}:</span> {{ auth.user.id }}</div>
          <div>
            <span class="font-semibold">{{ t('profile.fullName') }}</span> {{ auth.user.full_name }}
          </div>
          <div><span class="font-semibold">{{ t('dashboard.email') }}</span> {{ auth.user.email }}</div>
          <div class="flex items-center gap-2">
            <span class="font-semibold">{{ t('dashboard.role') }}</span>
            <Badge :variant="isTeacher ? 'info' : 'success'">
              {{ isTeacher ? t('common.teacher') : t('common.student') }}
            </Badge>
          </div>

          <template v-if="teacherDetail">
            <div>
              <span class="font-semibold">{{ t('profile.teacherId') }}</span> {{ teacherDetail.id }}
            </div>
            <div>
              <span class="font-semibold">{{ t('profile.institute') }}</span>
              {{ teacherDetail.institute ?? '—' }}
            </div>
            <div>
              <span class="font-semibold">{{ t('profile.joinedSince') }}</span>
              {{ teacherDetail.joined_since ?? '—' }}
            </div>
            <div>
              <span class="font-semibold">{{ t('common.status') }}:</span>
              {{ teacherDetail.status ?? '—' }}
            </div>
          </template>

          <template v-else-if="studentDetail">
            <div>
              <span class="font-semibold">{{ t('profile.studentId') }}</span> {{ studentDetail.id }}
            </div>
            <div>
              <span class="font-semibold">{{ t('profile.phone') }}</span> {{ studentDetail.phone ?? '—' }}
            </div>
            <div>
              <span class="font-semibold">{{ t('profile.classId') }}</span>
              {{ studentDetail.student_class ?? '—' }}
            </div>
          </template>

          <Alert v-else variant="info">
            {{ t('profile.noProfileAlert') }}
          </Alert>
        </CardContent>
      </Card>

      <Card v-if="can('profile:create')">
        <CardHeader>
          <CardTitle>
            {{ isTeacher ? t('profile.completeTeacherProfile') : t('profile.completeStudentProfile') }}
          </CardTitle>
          <CardDescription>POST /auth/user/info</CardDescription>
        </CardHeader>
        <CardContent>
          <form class="space-y-4" @submit.prevent="handleCreateProfile">
            <template v-if="isTeacher">
              <div class="space-y-1.5">
                <label for="prof-institute" class="text-sm font-medium">{{
                  t('profile.instituteLabel')
                }}</label>
                <Input
                  id="prof-institute"
                  v-model="institute"
                  :placeholder="t('profile.institutePlaceholder')"
                  required
                />
              </div>

              <div class="space-y-1.5">
                <label for="prof-joined" class="text-sm font-medium">{{
                  t('profile.joinedSinceLabel')
                }}</label>
                <Input id="prof-joined" v-model="joinedSince" type="date" required />
              </div>

              <div class="space-y-1.5">
                <label for="prof-status" class="text-sm font-medium">{{ t('common.status') }}</label>
                <Select id="prof-status" v-model="teacherStatus">
                  <option value="ATV">{{ t('status.teacher.ATV') }}</option>
                  <option value="INA">{{ t('status.teacher.INA') }}</option>
                  <option value="ABS">{{ t('status.teacher.ABS') }}</option>
                </Select>
              </div>
            </template>

            <template v-else>
              <div class="space-y-1.5">
                <label for="prof-phone" class="text-sm font-medium">{{
                  t('profile.phoneLabel')
                }}</label>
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
                  {{ t('profile.studentClassLabel') }}
                </label>
                <Select id="prof-class" v-model="selectedClassId">
                  <option value="">{{ t('common.none') }}</option>
                  <option v-for="c in classes" :key="c.id" :value="String(c.id)">
                    {{ c.major || t('profile.generalClass') }} - K{{ c.generation }} ({{
                      c.intake_year
                    }}-{{ c.graduation_year }})
                  </option>
                </Select>
              </div>
            </template>

            <Button type="submit" :loading="savingProfile">{{ t('profile.saveProfile') }}</Button>
          </form>
        </CardContent>
      </Card>
    </div>

    <Card>
      <CardHeader class="flex-row items-center justify-between space-y-0">
        <CardTitle>{{ t('profile.studentClasses') }}</CardTitle>
        <div class="flex items-center gap-2">
          <Button variant="outline" size="sm" :loading="loadingClasses" @click="loadClasses">
            {{ t('common.refresh') }}
          </Button>
          <Button v-permission="'classes:create'" size="sm" @click="showClassDialog = true">
            {{ t('profile.newClass') }}
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">{{ t('common.id') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('profile.major') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('profile.generation') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('profile.intakeYear') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('profile.graduationYear') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="classes.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingClasses ? t('profile.loadingClasses') : t('profile.noClassesFound') }}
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

    <Dialog v-model:open="showClassDialog" :title="t('profile.createClassTitle')">
      <form class="space-y-4" @submit.prevent="handleCreateClass">
        <div class="space-y-1.5">
          <label for="cls-major" class="text-sm font-medium">{{ t('profile.major') }}</label>
          <Input id="cls-major" v-model="newMajor" :placeholder="t('profile.majorPlaceholder')" />
        </div>
        <div class="space-y-1.5">
          <label for="cls-gen" class="text-sm font-medium">{{ t('profile.generation') }}</label>
          <Input id="cls-gen" v-model="newGeneration" type="number" min="1" required />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div class="space-y-1.5">
            <label for="cls-intake" class="text-sm font-medium">{{ t('profile.intakeYear') }}</label>
            <Input id="cls-intake" v-model="newIntakeYear" type="number" min="1990" required />
          </div>
          <div class="space-y-1.5">
            <label for="cls-grad" class="text-sm font-medium">{{
              t('profile.graduationYear')
            }}</label>
            <Input id="cls-grad" v-model="newGraduationYear" type="number" min="1990" required />
          </div>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showClassDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :loading="creatingClass">{{ t('common.create') }}</Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
