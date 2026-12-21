<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import LanguageSelect from '@/components/LanguageSelect.vue'
import Alert from '@/components/ui/Alert.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardDescription from '@/components/ui/CardDescription.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import Input from '@/components/ui/Input.vue'
import { useToast } from '@/components/ui/toast'
import { extractApiErrorMessage } from '@/api/client'
import { useI18n } from '@/i18n'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const { toast } = useToast()
const auth = useAuthStore()
const { t } = useI18n()

const email = ref('')
const password = ref('')
const errorMessage = ref('')
const loading = ref(false)

async function handleSubmit() {
  errorMessage.value = ''
  loading.value = true
  try {
    await auth.login({ email: email.value, password: password.value })
    toast({
      variant: 'success',
      title: t('auth.signedInToast'),
      description: t('auth.welcomeBack', {
        name: auth.user?.full_name ?? t('auth.userFallback'),
      }),
    })
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.push(redirect)
  } catch (err: unknown) {
    errorMessage.value = extractApiErrorMessage(err, t('auth.invalidCredentials'))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="relative min-h-screen grid place-items-center bg-muted/40 p-4">
    <div class="absolute right-4 top-4">
      <LanguageSelect />
    </div>
    <Card class="w-full max-w-md">
      <CardHeader>
        <CardTitle class="text-2xl">{{ t('auth.loginTitle') }}</CardTitle>
        <CardDescription>{{ t('common.appName') }}</CardDescription>
      </CardHeader>

      <CardContent>
        <form class="space-y-4" @submit.prevent="handleSubmit">
          <div class="space-y-1.5">
            <label for="login-email" class="text-sm font-medium">{{ t('auth.email') }}</label>
            <Input
              id="login-email"
              v-model="email"
              type="email"
              autocomplete="email"
              placeholder="you@example.com"
              required
            />
          </div>

          <div class="space-y-1.5">
            <label for="login-password" class="text-sm font-medium">{{ t('auth.password') }}</label>
            <Input
              id="login-password"
              v-model="password"
              type="password"
              autocomplete="current-password"
              required
            />
          </div>

          <Alert v-if="errorMessage" variant="destructive">
            {{ errorMessage }}
          </Alert>

          <Button type="submit" class="w-full" :loading="loading">
            {{ loading ? t('auth.signingIn') : t('auth.signIn') }}
          </Button>
        </form>

        <p class="mt-5 text-center text-sm text-muted-foreground">
          {{ t('auth.noAccount') }}
          <router-link :to="{ name: 'signup' }" class="font-medium text-foreground underline">
            {{ t('auth.signUp') }}
          </router-link>
        </p>
      </CardContent>
    </Card>
  </main>
</template>
