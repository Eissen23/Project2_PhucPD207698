<script setup lang="ts">
import { useToast, type ToastVariant } from '@/components/ui/toast'
import { cn } from '@/lib/utils'

const { toasts, dismiss } = useToast()

const variantClasses: Record<ToastVariant, string> = {
  default: 'border-border bg-background text-foreground',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  error: 'border-red-200 bg-red-50 text-red-900',
  info: 'border-sky-200 bg-sky-50 text-sky-900',
  warning: 'border-amber-200 bg-amber-50 text-amber-900',
}
</script>

<template>
  <div
    class="fixed top-4 right-4 z-[60] flex w-full max-w-sm flex-col gap-2 pointer-events-none"
    aria-live="polite"
  >
    <div
      v-for="item in toasts"
      :key="item.id"
      :class="
        cn(
          'pointer-events-auto flex items-start justify-between gap-3 rounded-lg border p-4 shadow-md transition-all',
          variantClasses[item.variant],
        )
      "
    >
      <div class="space-y-0.5">
        <p class="text-sm font-semibold">{{ item.title }}</p>
        <p v-if="item.description" class="text-xs opacity-90">{{ item.description }}</p>
      </div>
      <button
        type="button"
        class="text-xs opacity-60 hover:opacity-100 cursor-pointer"
        aria-label="Dismiss"
        @click="dismiss(item.id)"
      >
        ✕
      </button>
    </div>
  </div>
</template>
