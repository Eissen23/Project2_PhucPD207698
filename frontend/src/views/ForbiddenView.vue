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
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
</script>

<template>
  <AppLayout>
    <Card>
      <CardHeader>
        <CardTitle class="text-xl">403 — Access Denied</CardTitle>
        <CardDescription>Global permission check blocked this route</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <Alert variant="destructive">
          Your account ({{ auth.user?.email }}, role:
          {{ auth.isTeacher ? 'Teacher' : 'Student' }}) does not have the required permissions to
          view this page.
        </Alert>
        <Button @click="router.push({ name: 'dashboard' })">Back to Dashboard</Button>
      </CardContent>
    </Card>
  </AppLayout>
</template>
