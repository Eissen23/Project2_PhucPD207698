<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const errorMessage = ref('')
const loading = ref(false)

async function handleSubmit() {
  errorMessage.value = ''
  loading.value = true
  try {
    await auth.login({ email: email.value, password: password.value })
    await router.push({ name: 'dashboard' })
  } catch (err: unknown) {
    errorMessage.value = 'Invalid email or password.'
    console.error(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-container">
    <section class="auth-card">
      <h1>Sign in</h1>
      <p class="subtitle">Quản Lý Đồ Án</p>

      <form @submit.prevent="handleSubmit" class="form">
        <label>
          <span>Email</span>
          <input v-model="email" type="email" required autocomplete="email" />
        </label>

        <label>
          <span>Password</span>
          <input v-model="password" type="password" required autocomplete="current-password" />
        </label>

        <p v-if="errorMessage" class="error">{{ errorMessage }}</p>

        <button type="submit" :disabled="loading">
          {{ loading ? 'Signing in...' : 'Sign in' }}
        </button>
      </form>

      <p class="footer-link">
        Don't have an account?
        <router-link :to="{ name: 'signup' }">Sign up</router-link>
      </p>
    </section>
  </main>
</template>
