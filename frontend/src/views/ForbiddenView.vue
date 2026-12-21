<script setup lang="ts">
import { useRouter } from 'vue-router'
import Alert from '@/components/ui/Alert.vue'
import Button from '@/components/ui/Button.vue'
import Card from '@/components/ui/Card.vue'
import CardContent from '@/components/ui/CardContent.vue'
import CardDescription from '@/components/ui/CardDescription.vue'
import CardHeader from '@/components/ui/CardHeader.vue'
import CardTitle from '@/components/ui/CardTitle.vue'
import AppLayout from '@/layouts/AppLayout.vue'
import { useI18n } from '@/i18n'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const { t } = useI18n()
</script>

<template>
  <AppLayout>
    <Card>
      <CardHeader>
        <CardTitle class="text-xl">{{ t('forbidden.title') }}</CardTitle>
        <CardDescription>{{ t('forbidden.subtitle') }}</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <Alert variant="destructive">
          {{
            t('forbidden.message', {
              email: auth.user?.email ?? '',
              role: auth.isTeacher ? t('common.teacher') : t('common.student'),
            })
          }}
        </Alert>
        <Button @click="router.push({ name: 'dashboard' })">
          {{ t('forbidden.backToDashboard') }}
        </Button>
      </CardContent>
    </Card>
  </AppLayout>
</template>
