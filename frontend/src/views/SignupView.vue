<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import Alert from '@/components/ui/Alert.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardDescription from '@/components/ui/CardDescription.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import Checkbox from '@/components/ui/Checkbox.vue'
import Input from '@/components/ui/Input.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const { toast } = useToast()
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
    toast({
      variant: 'success',
      title: 'Account created',
      description: 'You can now sign in with your new account.',
    })
    await router.push({ name: 'login' })
  } catch (err: unknown) {
    errorMessage.value = extractApiErrorMessage(err, 'Could not create account.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="min-h-screen grid place-items-center bg-muted/40 p-4">
    <Card class="w-full max-w-md">
      <CardHeader>
        <CardTitle class="text-2xl">Create account</CardTitle>
        <CardDescription>Quản Lý Đồ Án</CardDescription>
      </CardHeader>

      <CardContent>
        <form class="space-y-4" @submit.prevent="handleSubmit">
          <div class="space-y-1.5">
            <label for="signup-name" class="text-sm font-medium">Full name</label>
            <Input id="signup-name" v-model="fullName" placeholder="Nguyen Van A" required />
          </div>

          <div class="space-y-1.5">
            <label for="signup-email" class="text-sm font-medium">Email</label>
            <Input
              id="signup-email"
              v-model="email"
              type="email"
              autocomplete="email"
              placeholder="you@example.com"
              required
            />
          </div>

          <div class="space-y-1.5">
            <label for="signup-password" class="text-sm font-medium">Password</label>
            <Input
              id="signup-password"
              v-model="password"
              type="password"
              minlength="8"
              autocomplete="new-password"
              required
            />
          </div>

          <div class="space-y-1.5">
            <label for="signup-repassword" class="text-sm font-medium">Confirm password</label>
            <Input
              id="signup-repassword"
              v-model="rePassword"
              type="password"
              minlength="8"
              autocomplete="new-password"
              required
            />
          </div>

          <div class="flex items-center gap-2">
            <Checkbox id="signup-teacher" v-model="isTeacher" />
            <label for="signup-teacher" class="text-sm font-medium cursor-pointer">
              Register as teacher
            </label>
          </div>

          <Alert v-if="errorMessage" variant="destructive">
            {{ errorMessage }}
          </Alert>

          <Button type="submit" class="w-full" :loading="loading">
            {{ loading ? 'Creating account...' : 'Sign up' }}
          </Button>
        </form>

        <p class="mt-5 text-center text-sm text-muted-foreground">
          Already have an account?
          <router-link :to="{ name: 'login' }" class="font-medium text-foreground underline">
            Sign in
          </router-link>
        </p>
      </CardContent>
    </Card>
  </main>
</template>
