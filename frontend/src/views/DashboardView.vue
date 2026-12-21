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
import { useI18n } from '@/i18n'
import { usePermission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const { toast } = useToast()
const auth = useAuthStore()
const { isTeacher, hasProfile } = usePermission()
const { t, locale } = useI18n()

const refreshing = ref(false)
const reloadingMe = ref(false)

const tokenExpiryDisplay = computed(() => {
  const exp = auth.jwtPayload?.exp
  if (exp) {
    return new Date(exp * 1000).toLocaleString(locale.value === 'vi' ? 'vi-VN' : 'en-US')
  }
  return auth.accessExpires ?? t('common.unknown')
})

async function handleRefreshToken() {
  refreshing.value = true
  try {
    const ok = await auth.refreshSession()
    if (ok) {
      toast({
        variant: 'success',
        title: t('dashboard.jwtRefreshed'),
        description: t('dashboard.jwtRefreshedDesc'),
      })
    } else {
      toast({
        variant: 'error',
        title: t('dashboard.refreshFailed'),
        description: t('dashboard.refreshFailedDesc'),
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
      title: t('dashboard.userReloaded'),
      description: t('dashboard.userReloadedDesc'),
    })
  } catch (err: unknown) {
    toast({
      variant: 'error',
      title: t('common.error'),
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
      <h1 class="text-2xl font-bold tracking-tight">{{ t('dashboard.title') }}</h1>
      <p class="text-sm text-muted-foreground">
        {{ t('dashboard.subtitle') }}
      </p>
    </div>

    <div class="grid gap-4 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>{{ t('dashboard.accountRole') }}</CardTitle>
        </CardHeader>
        <CardContent v-if="auth.user" class="space-y-3 text-sm">
          <div><span class="font-semibold">{{ t('dashboard.name') }}</span> {{ auth.user.full_name }}</div>
          <div><span class="font-semibold">{{ t('dashboard.email') }}</span> {{ auth.user.email }}</div>
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-semibold">{{ t('dashboard.role') }}</span>
            <Badge :variant="isTeacher ? 'info' : 'success'">
              {{ isTeacher ? t('common.teacher') : t('common.student') }}
            </Badge>
            <Badge :variant="hasProfile ? 'success' : 'warning'">
              {{ hasProfile ? t('dashboard.profileComplete') : t('dashboard.profileMissing') }}
            </Badge>
          </div>
          <div class="flex flex-wrap gap-2 pt-2">
            <Button variant="outline" size="sm" :loading="reloadingMe" @click="handleReloadMe">
              {{ t('dashboard.reloadMe') }}
            </Button>
            <Button size="sm" @click="router.push({ name: 'profile' })">
              {{ t('dashboard.openProfileClasses') }}
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{{ t('dashboard.jwtSession') }}</CardTitle>
        </CardHeader>
        <CardContent class="space-y-3 text-sm">
          <div>
            <span class="font-semibold">{{ t('dashboard.tokenSubject') }}</span>
            {{ auth.jwtPayload?.user_id ?? '—' }}
          </div>
          <div>
            <span class="font-semibold">{{ t('dashboard.accessExpires') }}</span>
            {{ tokenExpiryDisplay }}
          </div>
          <div>
            <span class="font-semibold">{{ t('dashboard.refreshExpires') }}</span>
            {{ auth.refreshExpires ?? t('dashboard.storedInJwt') }}
          </div>
          <div class="pt-2">
            <Button variant="secondary" size="sm" :loading="refreshing" @click="handleRefreshToken">
              {{ t('dashboard.refreshAccessToken') }}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>

    <div class="grid gap-4 md:grid-cols-3">
      <Card v-permission="'subjects:view'">
        <CardHeader>
          <CardTitle>{{ t('nav.subjects') }}</CardTitle>
          <CardDescription>{{ t('dashboard.subjectsDesc') }}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'subjects' })">
            {{ t('dashboard.goToSubjects') }}
          </Button>
        </CardContent>
      </Card>

      <Card v-permission="'groups:view'">
        <CardHeader>
          <CardTitle>{{ t('nav.groups') }}</CardTitle>
          <CardDescription>{{ t('dashboard.groupsDesc') }}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'groups' })">
            {{ t('dashboard.goToGroups') }}
          </Button>
        </CardContent>
      </Card>

      <Card v-permission="'meetings:view'">
        <CardHeader>
          <CardTitle>{{ t('nav.meetings') }}</CardTitle>
          <CardDescription>{{ t('dashboard.meetingsDesc') }}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="outline" size="sm" @click="router.push({ name: 'meetings' })">
            {{ t('dashboard.goToMeetings') }}
          </Button>
        </CardContent>
      </Card>
    </div>
  </AppLayout>
</template>
