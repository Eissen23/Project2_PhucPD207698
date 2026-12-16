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
import type { Meeting, Report, StudentGroup } from '@/types/domain'

const { toast } = useToast()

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
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString()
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
      title: 'Failed to load meetings',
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
      title: 'Failed to load reports',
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
      title: 'Meeting Scheduled',
      description: res.message ?? 'Meeting created successfully.',
    })
    showMeetingDialog.value = false
    meetingDate.value = ''
    meetingNote.value = ''
    await loadMeetings()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Schedule Failed',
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
        title: 'Report Updated',
        description: res.message ?? 'Report updated successfully.',
      })
    } else {
      const res = await meetingsApi.createReport({
        meeting,
        cloud_url: reportCloudUrl.value.trim() || null,
        report: reportContent.value.trim(),
      })
      toast({
        variant: 'success',
        title: 'Report Submitted',
        description: res.message ?? 'Report created successfully.',
      })
    }
    showReportDialog.value = false
    await loadReports()
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Report Save Failed',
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
      <h1 class="text-2xl font-bold tracking-tight">Meetings &amp; Reports</h1>
      <p class="text-sm text-muted-foreground">
        Endpoints: <code>/meetings/</code> &amp; <code>/meetings/reports</code>
      </p>
    </div>

    <Card>
      <CardHeader class="flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle>Meetings</CardTitle>
        <div class="flex flex-wrap items-center gap-2">
          <Select v-model="filterGroupId" class="w-48" @change="loadMeetings">
            <option value="">All groups</option>
            <option v-for="g in groups" :key="g.id" :value="String(g.id)">
              {{ g.project_title }}
            </option>
          </Select>
          <Button variant="outline" size="sm" :loading="loadingMeetings" @click="loadMeetings">
            Refresh
          </Button>
          <Button v-permission="'meetings:create'" size="sm" @click="showMeetingDialog = true">
            Schedule Meeting
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">ID</th>
                <th class="px-4 py-2.5 font-medium">Group ID</th>
                <th class="px-4 py-2.5 font-medium">Schedule Date</th>
                <th class="px-4 py-2.5 font-medium">Note</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="meetings.length === 0">
                <td colspan="4" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingMeetings ? 'Loading meetings...' : 'No meetings found.' }}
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
        <CardTitle>Meeting Reports</CardTitle>
        <div class="flex flex-wrap items-center gap-2">
          <Select v-model="filterMeetingId" class="w-56" @change="loadReports">
            <option value="">All meetings</option>
            <option v-for="m in meetings" :key="m.id" :value="String(m.id)">
              Meeting #{{ m.id }} ({{ formatDate(m.schedule_date) }})
            </option>
          </Select>
          <Button variant="outline" size="sm" :loading="loadingReports" @click="loadReports">
            Refresh
          </Button>
          <Button v-permission="'reports:create'" size="sm" @click="openCreateReport">
            Submit Report
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        <div class="overflow-x-auto rounded-md border">
          <table class="w-full text-sm">
            <thead class="border-b bg-muted/50 text-left">
              <tr>
                <th class="px-4 py-2.5 font-medium">ID</th>
                <th class="px-4 py-2.5 font-medium">Meeting ID</th>
                <th class="px-4 py-2.5 font-medium">Report Summary</th>
                <th class="px-4 py-2.5 font-medium">Cloud URL</th>
                <th class="px-4 py-2.5 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="reports.length === 0">
                <td colspan="5" class="px-4 py-6 text-center text-muted-foreground">
                  {{ loadingReports ? 'Loading reports...' : 'No reports found.' }}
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
                    Open Link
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
                    Edit
                  </Button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>

    <Dialog v-model:open="showMeetingDialog" title="Schedule Meeting">
      <form class="space-y-4" @submit.prevent="handleCreateMeeting">
        <div class="space-y-1.5">
          <label for="mtg-group" class="text-sm font-medium">Student Group</label>
          <Select id="mtg-group" v-model="meetingGroupId" required>
            <option value="" disabled>Select a group</option>
            <option v-for="g in groups" :key="g.id" :value="String(g.id)">
              {{ g.project_title }}
            </option>
          </Select>
        </div>
        <div class="space-y-1.5">
          <label for="mtg-date" class="text-sm font-medium">Schedule Date &amp; Time</label>
          <Input id="mtg-date" v-model="meetingDate" type="datetime-local" required />
        </div>
        <div class="space-y-1.5">
          <label for="mtg-note" class="text-sm font-medium">Note (max 254 chars)</label>
          <Textarea id="mtg-note" v-model="meetingNote" maxlength="254" />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showMeetingDialog = false">
            Cancel
          </Button>
          <Button type="submit" :disabled="!meetingGroupId || !meetingDate" :loading="creatingMeeting">
            Schedule
          </Button>
        </div>
      </form>
    </Dialog>

    <Dialog
      v-model:open="showReportDialog"
      :title="editingReportId !== null ? 'Edit Report' : 'Submit Report'"
    >
      <form class="space-y-4" @submit.prevent="handleSaveReport">
        <div class="space-y-1.5">
          <label for="rep-meeting" class="text-sm font-medium">Meeting</label>
          <Select id="rep-meeting" v-model="reportMeetingId" required>
            <option value="" disabled>Select a meeting</option>
            <option v-for="m in meetings" :key="m.id" :value="String(m.id)">
              Meeting #{{ m.id }} ({{ formatDate(m.schedule_date) }})
            </option>
          </Select>
        </div>
        <div class="space-y-1.5">
          <label for="rep-url" class="text-sm font-medium">Cloud URL (max 100 chars)</label>
          <Input
            id="rep-url"
            v-model="reportCloudUrl"
            maxlength="100"
            placeholder="https://drive.google.com/..."
          />
        </div>
        <div class="space-y-1.5">
          <label for="rep-content" class="text-sm font-medium">Report</label>
          <Textarea id="rep-content" v-model="reportContent" required />
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <Button variant="outline" type="button" @click="showReportDialog = false">Cancel</Button>
          <Button type="submit" :disabled="!reportMeetingId" :loading="savingReport">
            {{ editingReportId !== null ? 'Update Report' : 'Submit Report' }}
          </Button>
        </div>
      </form>
    </Dialog>
  </AppLayout>
</template>
