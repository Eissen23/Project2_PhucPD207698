<script setup lang="ts">
import { computed } from 'vue'
import { cn } from '@/lib/utils'

interface Props {
  variant?: 'default' | 'destructive' | 'warning' | 'info' | 'success'
  class?: string
}

const props = withDefaults(defineProps<Props>(), {
  variant: 'default',
})

const variantClasses: Record<NonNullable<Props['variant']>, string> = {
  default: 'bg-background text-foreground border-border',
  destructive: 'border-red-200 bg-red-50 text-red-800',
  warning: 'border-amber-200 bg-amber-50 text-amber-900',
  info: 'border-sky-200 bg-sky-50 text-sky-900',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
}

const classes = computed(() =>
  cn('w-full rounded-lg border px-4 py-3 text-sm', variantClasses[props.variant], props.class),
)
</script>

<template>
  <div role="alert" :class="classes">
    <slot />
  </div>
</template>
