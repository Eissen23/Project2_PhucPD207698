<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardDescription from '@/components/ui/CardDescription.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import AppLayout from '@/layouts/AppLayout.vue'
import { usePermission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const { toast } = useToast()
const auth = useAuthStore()
const { isTeacher, hasProfile } = usePermission()

const refreshing = ref(false)
const reloadingMe = ref(false)

const tokenExpiryDisplay = computed(() => {
  const exp = auth.jwtPayload?.exp
  if (exp) {
    return new Date(exp * 1000).toLocaleString()
  }
  return auth.accessExpires ?? 'Unknown'
})

async function handleRefreshToken() {
  refreshing.value = true
  try {
    const ok = await auth.refreshSession()
    if (ok) {
      toast({
        variant: 'success',
        title: 'JWT Refreshed',
        description: 'Access token refreshed via /token/token/refresh/.',
      })
    } else {
      toast({
        variant: 'error',
        title: 'Refresh Failed',
        description: 'Session expired. Please sign in again.',
      })
      await router.push({ name: 'login' })
    }
  } finally {
    refreshing.value = false
  }
}

async function handleReloadMe() {
  reloadingMe.value = true
  try {
    await auth.fetchMe()
    toast({
      variant: 'info',
      title: 'User Reloaded',
      description: 'Fetched latest user & profile from /auth/user/me.',
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: 'Error',
      description: extractApiErrorMessage(err),
    })
  } finally {
    reloadingMe.value = false
  }
}
</script>

<template>
  <AppLayout>
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Dashboard</h1>
      <p class="text-sm text-muted-foreground">
        Overview of your account, JWT session, and role-based workspace
      </p>
    </div>

    <div class="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Account &amp; Role</CardTitle>
        </CardHeader>
        <CardContent v-if="auth.user" class="space-y-3 text-sm">
          <div><span class="font-semibold">Name:</span> {{ auth.user.full_name }}</div>
          <div><span class="font-semibold">Email:</span> {{ auth.user.email }}</div>
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-semibold">Role:</span>
            <Badge :variant="isTeacher ? 'info' : 'success'">
              {{ isTeacher ? 'Teacher' : 'Student' }}
            </Badge>
            <Badge :variant="hasProfile ? 'success' : 'warning'">
              {{ hasProfile ? 'Profile Complete' : 'Profile Missing' }}
            </Badge>
          </div>
          <div class="flex flex-wrap gap-2 pt-2">
            <Button variant="outline" size="sm" :loading="reloadingMe" @click="handleReloadMe">
              Reload /auth/user/me
            </Button>
            <Button size="sm" @click="router.push({ name: 'profile' })">
              Open Profile &amp; Classes
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>JWT Session</CardTitle>
        </CardHeader>
        <CardContent class="space-y-3 text-sm">
          <div>
            <span class="font-semibold">Token Subject (user_id):</span>
            {{ auth.jwtPayload?.user_id ?? '—' }}
          </div>
          <div>
            <span class="font-semibold">Access Expires:</span>
            {{ tokenExpiryDisplay }}
          </div>
          <div>
            <span class="font-semibold">Refresh Expires:</span>
            {{ auth.refreshExpires ?? 'Stored in JWT' }}
          </div>
          <div class="pt-2">
            <Button variant="secondary" size="sm" :loading="refreshing" @click="handleRefreshToken">
              Refresh Access Token
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>

    <div class="grid gap-4 md:grid-cols-3">
      <Card v-permission="'subjects:view'">
        <CardHeader>
          <CardTitle>Subjects</CardTitle>
          <CardDescription>Manage subjects &amp; teacher assignments</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'subjects' })">
            Go to Subjects
          </Button>
        </CardContent>
      </Card>

      <Card v-permission="'groups:view'">
        <CardHeader>
          <CardTitle>Groups &amp; Tasks</CardTitle>
          <CardDescription>Student groups, members, and project tasks</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'groups' })">
            Go to Groups
          </Button>
        </CardContent>
      </Card>

      <Card v-permission="'meetings:view'">
        <CardHeader>
          <CardTitle>Meetings &amp; Reports</CardTitle>
          <CardDescription>Schedule meetings and submit progress reports</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'meetings' })">
            Go to Meetings
          </Button>
        </CardContent>
      </Card>
    </div>
  </AppLayout>
</template>
