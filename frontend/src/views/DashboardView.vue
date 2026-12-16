<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

async function handleLogout() {
  auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="dashboard">
    <header class="topbar">
      <strong>Quản Lý Đồ Án</strong>
      <div class="user-actions">
        <span v-if="auth.user">
          {{ auth.user.full_name }} ({{ auth.user.is_teacher ? 'Teacher' : 'Student' }})
        </span>
        <button type="button" @click="handleLogout">Log out</button>
      </div>
    </header>

    <main class="content">
      <h2>Dashboard</h2>
      <p v-if="auth.user">Signed in as {{ auth.user.email }}</p>
      <pre class="detail-box">{{ auth.detail }}</pre>
    </main>
  </div>
</template>
