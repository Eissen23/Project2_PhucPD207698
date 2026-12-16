<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Alert from '@/components/ui/Alert.vue'
import Badge from '@/components/ui/Badge.vue'
import Button from '@/components/ui/Button.vue'
import { usePermission, type Permission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

interface NavItem {
  label: string
  routeName: string
  permission?: Permission
}

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { can, isTeacher, hasProfile } = usePermission()

const navItems: NavItem[] = [
  { label: 'Dashboard', routeName: 'dashboard' },
  { label: 'Profile & Classes', routeName: 'profile', permission: 'profile:view' },
  { label: 'Subjects', routeName: 'subjects', permission: 'subjects:view' },
  { label: 'Groups & Tasks', routeName: 'groups', permission: 'groups:view' },
  { label: 'Meetings & Reports', routeName: 'meetings', permission: 'meetings:view' },
]

const visibleNavItems = computed(() =>
  navItems.filter((item) => !item.permission || can(item.permission)),
)

async function handleLogout() {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="min-h-screen flex flex-col bg-muted/30">
    <header class="sticky top-0 z-20 border-b bg-background/95 backdrop-blur">
      <div class="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-3">
        <div class="flex flex-wrap items-center gap-6">
          <router-link :to="{ name: 'dashboard' }" class="text-base font-bold tracking-tight">
            Quản Lý Đồ Án
          </router-link>

          <nav class="flex flex-wrap items-center gap-1" aria-label="Primary">
            <router-link
              v-for="item in visibleNavItems"
              :key="item.routeName"
              :to="{ name: item.routeName }"
              class="rounded-md px-3 py-1.5 text-sm font-medium transition-colors"
              :class="
                route.name === item.routeName
                  ? 'bg-primary text-primary-foreground'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
              "
            >
              {{ item.label }}
            </router-link>
          </nav>
        </div>

        <div class="flex items-center gap-2.5">
          <template v-if="auth.user">
            <span class="text-sm font-medium">{{ auth.user.full_name }}</span>
            <Badge :variant="isTeacher ? 'info' : 'success'">
              {{ isTeacher ? 'Teacher' : 'Student' }}
            </Badge>
          </template>
          <Button variant="outline" size="sm" @click="handleLogout">Log out</Button>
        </div>
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 px-6 py-6 space-y-6">
      <Alert v-if="auth.user && !hasProfile && route.name !== 'profile'" variant="warning">
        Your {{ isTeacher ? 'teacher' : 'student' }} profile is incomplete.
        <router-link :to="{ name: 'profile' }" class="font-semibold underline">
          Complete your profile now
        </router-link>
        before using role-specific features.
      </Alert>

      <slot />
    </main>
  </div>
</template>
