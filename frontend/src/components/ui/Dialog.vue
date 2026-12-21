<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useI18n } from '@/i18n'

const { t } = useI18n()

interface Props {
  open: boolean
  title: string
  description?: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:open': [value: boolean]
}>()

function close() {
  emit('update:open', false)
}

function onKeyDown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.open) {
    close()
  }
}

onMounted(() => window.addEventListener('keydown', onKeyDown))
onUnmounted(() => window.removeEventListener('keydown', onKeyDown))
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-[1px]"
      @click.self="close"
    >
      <div
        role="dialog"
        aria-modal="true"
        class="w-full max-w-lg rounded-xl border bg-background p-6 shadow-lg"
      >
        <div class="flex items-start justify-between gap-4 mb-4">
          <div>
            <h2 class="text-lg font-semibold leading-none tracking-tight">{{ title }}</h2>
            <p v-if="description" class="mt-1.5 text-sm text-muted-foreground">
              {{ description }}
            </p>
          </div>
          <button
            type="button"
            class="rounded-md p-1 text-muted-foreground hover:bg-accent hover:text-foreground cursor-pointer"
            :aria-label="t('common.close')"
            @click="close"
          >
            ✕
          </button>
        </div>

        <slot />
      </div>
    </div>
  </Teleport>
</template>
