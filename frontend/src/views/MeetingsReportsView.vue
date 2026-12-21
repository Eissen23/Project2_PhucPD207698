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
import Textarea from '@/components/ui/Textarea.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import { groupsApi } from '@/api/groups'
import { meetingsApi } from '@/api/meetings'
import AppLayout from '@/layouts/AppLayout.vue'
import { useI18n } from '@/i18n'
import type { Meeting, Report, StudentGroup } from '@/types/domain'

const { toast } = useToast()
const { t, locale } = useI18n()

const groups = ref<StudentGroup[]>([])
const meetings = ref<Meeting[]>([])
const reports = ref<Report[]>([])

const filterGroupId = ref('')
const filterMeetingId = ref('')

const loadingMeetings = ref(false)
const loadingReports = ref(false)

// Create Meeting dialog
const showMeetingDialog = ref(false)
const creatingMeeting = ref(false)
const meetingGroupId = ref('')
const meetingDate = ref('')
const meetingNote = ref('')

// Create / Edit Report dialog
const showReportDialog = ref(false)
const savingReport = ref(false)
const editingReportId = ref<number | null>(null)
const reportMeetingId = ref('')
const reportCloudUrl = ref('')
const reportContent = ref('')

function formatDate(iso: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleString(locale.value === 'vi' ? 'vi-VN' : 'en-US')
}

async function loadGroups() {
  try {
    const res = await groupsApi.listGroups()
    groups.value = res.data ?? []
  } catch {
    // Non-blocking
  }
}

async function loadMeetings() {
  loadingMeetings.value = true
  try {
    const res = await meetingsApi.listMeetings(
      filterGroupId.value ? Number(filterGroupId.value) : undefined,
    )
    meetings.value = res.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('meetings.failedLoadMeetings'),
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingMeetings.value = false
  }
}

async function loadReports() {
  loadingReports.value = true
  try {
    const res = await meetingsApi.listReports(
      filterMeetingId.value ? Number(filterMeetingId.value) : undefined,
    )
    reports.value = res.data ?? []
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('meetings.failedLoadReports'),
      description: extractApiErrorMessage(err),
    })
  } finally {
    loadingReports.value = false
  }
}

async function handleCreateMeeting() {
  if (!meetingGroupId.value || !meetingDate.value) return
  creatingMeeting.value = true
  try {
    const isoDate = new Date(meetingDate.value).toISOString()
    const res = await meetingsApi.createMeeting({
      student_group: Number(meetingGroupId.value),
      schedule_date: isoDate,
      note: meetingNote.value.trim() || null,
    })
    toast({
      variant: 'success',
      title: t('meetings.meetingScheduled'),
      description: res.message ?? t('meetings.meetingScheduledDesc'),
    })
    showMeetingDialog.value = false
    meetingDate.value = ''
    meetingNote.value = ''
    await loadMeetings()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('meetings.scheduleFailed'),
      description: extractApiErrorMessage(err),
    })
  } finally {
    creatingMeeting.value = false
  }
}

function openCreateReport() {
  editingReportId.value = null
  reportMeetingId.value = meetings.value[0]?.id ? String(meetings.value[0].id) : ''
  reportCloudUrl.value = ''
  reportContent.value = ''
  showReportDialog.value = true
}

function openEditReport(report: Report) {
  editingReportId.value = report.id
  reportMeetingId.value = report.meeting ? String(report.meeting) : ''
  reportCloudUrl.value = report.cloud_url ?? ''
  reportContent.value = report.report ?? ''
  showReportDialog.value = true
}

async function handleSaveReport() {
  if (!reportMeetingId.value) return
  savingReport.value = true
  try {
    const meeting = Number(reportMeetingId.value)
    if (editingReportId.value !== null) {
      const res = await meetingsApi.updateReport({
        id: editingReportId.value,
        meeting,
        cloud_url: reportCloudUrl.value.trim() || null,
        report: reportContent.value.trim(),
      })
      toast({
        variant: 'success',
        title: t('meetings.reportUpdated'),
        description: res.message ?? t('meetings.reportUpdatedDesc'),
      })
    } else {
      const res = await meetingsApi.createReport({
        meeting,
        cloud_url: reportCloudUrl.value.trim() || null,
        report: reportContent.value.trim(),
      })
      toast({
        variant: 'success',
        title: t('meetings.reportSubmitted'),
        description: res.message ?? t('meetings.reportSubmittedDesc'),
      })
    }
    showReportDialog.value = false
    await loadReports()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('meetings.reportSaveFailed'),
      description: extractApiErrorMessage(err),
    })
  } finally {
    savingReport.value = false
  }
}

onMounted(async () => {
  await Promise.all([loadGroups(), loadMeetings(), loadReports()])
})
</script>

<template>
  <AppLayout>
    <div>
      <h1 class="text-2xl font-bold tracking-tight">{{ t('meetings.title') }}</h1>
      <p class="text-sm text-muted-foreground">
        {{ t('common.endpoints') }}: <code>/meetings/</code> &amp; <code>/meetings/reports</code>
      </p>
    </div>

    <Card>
      <CardHeader class="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle>{{ t('meetings.meetings') }}</CardTitle>
        <div class="flex flex-wrap items-center gap-2">
          <Select v-model="filterGroupId" class="w-48" @change="loadMeetings">
            <option value="">{{ t('meetings.allGroups') }}</option>
            <option v-for="g in groups" :key="g.id" :value="String(g.id)">
              {{ g.project_title }}
            </option>
          </Select>
          <Button variant="outline" size="sm" :loading="loadingMeetings" @click="loadMeetings">
            {{ t('common.refresh') }}
          </Button>
          <Button v-permission="'meetings:create'" size="sm" @click="showMeetingDialog = true">
            {{ t('meetings.scheduleMeeting') }}
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">{{ t('common.id') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.groupId') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.scheduleDate') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.note') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="meetings.length === 0">
                <td colspan="4" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingMeetings ? t('meetings.loadingMeetings') : t('meetings.noMeetings') }}
                </td>
              </tr>
              <tr
                v-for="m in meetings"
                :key="m.id"
                class="border-b last:border-0 hover:bg-muted/30"
              >
                <td class="px-4 py-2.5">{{ m.id }}</td>
                <td class="px-4 py-2.5">{{ m.student_group ?? '—' }}</td>
                <td class="px-4 py-2.5">{{ formatDate(m.schedule_date) }}</td>
                <td class="px-4 py-2.5">{{ m.note || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>

    <Card>
      <CardHeader class="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle>{{ t('meetings.meetingReports') }}</CardTitle>
        <div class="flex flex-wrap items-center gap-2">
          <Select v-model="filterMeetingId" class="w-56" @change="loadReports">
            <option value="">{{ t('meetings.allMeetings') }}</option>
            <option v-for="m in meetings" :key="m.id" :value="String(m.id)">
              {{ t('meetings.meetingOption', { id: m.id, date: formatDate(m.schedule_date) }) }}
            </option>
          </Select>
          <Button variant="outline" size="sm" :loading="loadingReports" @click="loadReports">
            {{ t('common.refresh') }}
          </Button>
          <Button v-permission="'reports:create'" size="sm" @click="openCreateReport">
            {{ t('meetings.submitReport') }}
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">{{ t('common.id') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.meetingId') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.reportSummary') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('meetings.cloudUrl') }}</th>
                <th class="px-4 py-2.5 font-medium">{{ t('common.actions') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="reports.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingReports ? t('meetings.loadingReports') : t('meetings.noReports') }}
                </td>
              </tr>
              <tr
                v-for="r in reports"
                :key="r.id"
                class="border-b last:border-0 hover:bg-muted/30"
              >
                <td class="px-4 py-2.5">{{ r.id }}</td>
                <td class="px-4 py-2.5">{{ r.meeting ?? '—' }}</td>
                <td class="px-4 py-2.5">{{ r.report || '—' }}</td>
                <td class="px-4 py-2.5">
                  <a
                    v-if="r.cloud_url"
                    :href="r.cloud_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="font-medium underline"
                  >
                    {{ t('common.openLink') }}
                  </a>
                  <span v-else>—</span>
                </td>
                <td class="px-4 py-2.5">
                  <Button
                    v-permission="'reports:update'"
                    variant="outline"
                    size="sm"
                    @click="openEditReport(r)"
                  >
                    {{ t('common.edit') }}
                  </Button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>

    <Dialog v-model:open="showMeetingDialog" :title="t('meetings.scheduleMeetingTitle')">
      <form class="space-y-4" @submit.prevent="handleCreateMeeting">
        <div class="space-y-1.5">
          <label for="mtg-group" class="text-sm font-medium">{{
            t('meetings.studentGroup')
          }}</label>
          <Select id="mtg-group" v-model="meetingGroupId" required>
            <option value="" disabled>{{ t('meetings.selectGroup') }}</option>
            <option v-for="g in groups" :key="g.id" :value="String(g.id)">
              {{ g.project_title }}
            </option>
          </Select>
        </div>
        <div class="space-y-1.5">
          <label for="mtg-date" class="text-sm font-medium">{{
            t('meetings.scheduleDateTime')
          }}</label>
          <Input id="mtg-date" v-model="meetingDate" type="datetime-local" required />
        </div>
        <div class="space-y-1.5">
          <label for="mtg-note" class="text-sm font-medium">{{ t('meetings.noteLabel') }}</label>
          <Textarea id="mtg-note" v-model="meetingNote" maxlength="254" />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showMeetingDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :disabled="!meetingGroupId || !meetingDate" :loading="creatingMeeting">
            {{ t('meetings.schedule') }}
          </Button>
        </div>
      </form>
    </Dialog>

    <Dialog
      v-model:open="showReportDialog"
      :title="
        editingReportId !== null ? t('meetings.editReportTitle') : t('meetings.submitReportTitle')
      "
    >
      <form class="space-y-4" @submit.prevent="handleSaveReport">
        <div class="space-y-1.5">
          <label for="rep-meeting" class="text-sm font-medium">{{ t('meetings.meeting') }}</label>
          <Select id="rep-meeting" v-model="reportMeetingId" required>
            <option value="" disabled>{{ t('meetings.selectMeeting') }}</option>
            <option v-for="m in meetings" :key="m.id" :value="String(m.id)">
              {{ t('meetings.meetingOption', { id: m.id, date: formatDate(m.schedule_date) }) }}
            </option>
          </Select>
        </div>
        <div class="space-y-1.5">
          <label for="rep-url" class="text-sm font-medium">{{
            t('meetings.cloudUrlLabel')
          }}</label>
          <Input
            id="rep-url"
            v-model="reportCloudUrl"
            maxlength="100"
            placeholder="https://drive.google.com/..."
          />
        </div>
        <div class="space-y-1.5">
          <label for="rep-content" class="text-sm font-medium">{{ t('meetings.report') }}</label>
          <Textarea id="rep-content" v-model="reportContent" required />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showReportDialog = false">
            {{ t('common.cancel') }}
          </Button>
          <Button type="submit" :disabled="!reportMeetingId" :loading="savingReport">
            {{
              editingReportId !== null ? t('meetings.updateReport') : t('meetings.submitReport')
            }}
          </Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
