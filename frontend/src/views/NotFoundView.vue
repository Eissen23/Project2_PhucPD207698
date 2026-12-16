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

const router = useRouter()
</script>

<template>
  <AppLayout>
    <Card>
      <CardHeader>
        <CardTitle class="text-xl">404 — Page Not Found</CardTitle>
        <CardDescription>Frontend route not found</CardDescription>
      </CardHeader>
      <CardContent class="space-y-4">
        <Alert variant="warning">The page you requested does not exist.</Alert>
        <Button @click="router.push({ name: 'dashboard' })">Back to Dashboard</Button>
      </CardContent>
    </Card>
  </AppLayout>
</template>
