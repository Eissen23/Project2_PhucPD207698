<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const fullName = ref('')
const email = ref('')
const password = ref('')
const rePassword = ref('')
const isTeacher = ref(false)
const errorMessage = ref('')
const loading = ref(false)

async function handleSubmit() {
  errorMessage.value = ''
  if (password.value !== rePassword.value) {
    errorMessage.value = 'Passwords do not match.'
    return
  }

  loading.value = true
  try {
    await auth.signup({
      full_name: fullName.value,
      email: email.value,
      password: password.value,
      re_password: rePassword.value,
      is_teacher: isTeacher.value,
    })
    await router.push({ name: 'login' })
  } catch (err: unknown) {
    errorMessage.value = 'Could not create account. Please check your details.'
    console.error(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-container">
    <section class="auth-card">
      <h1>Create account</h1>
      <p class="subtitle">Quản Lý Đồ Án</p>

      <form @submit.prevent="handleSubmit" class="form">
        <label>
          <span>Full name</span>
          <input v-model="fullName" type="text" required />
        </label>

        <label>
          <span>Email</span>
          <input v-model="email" type="email" required autocomplete="email" />
        </label>

        <label>
          <span>Password</span>
          <input v-model="password" type="password" minlength="8" required />
        </label>

        <label>
          <span>Confirm password</span>
          <input v-model="rePassword" type="password" minlength="8" required />
        </label>

        <label class="checkbox">
          <input v-model="isTeacher" type="checkbox" />
          <span>Register as teacher</span>
        </label>

        <p v-if="errorMessage" class="error">{{ errorMessage }}</p>

        <button type="submit" :disabled="loading">
          {{ loading ? 'Creating account...' : 'Sign up' }}
        </button>
      </form>

      <p class="footer-link">
        Already have an account?
        <router-link :to="{ name: 'login' }">Sign in</router-link>
      </p>
    </section>
  </main>
</template>
