<script setup lang="ts">
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import Toaster from '@/components/ui/Toaster.vue'
import { useI18n } from '@/i18n'
import { updateDocumentTitle } from '@/router'

const route = useRoute()
const { locale } = useI18n()

watch(locale, () => {
  updateDocumentTitle(route.meta.titleKey)
})
</script>

<template>
  <Toaster />
  <router-view />
</template>
