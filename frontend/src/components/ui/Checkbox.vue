<script setup lang="ts">
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

interface Props {
  modelValue?: boolean
  id?: string
  class?: string
}

defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

function onChange(event: Event) {
  emit('update:modelValue', (event.target as HTMLInputElement).checked)
}
</script>

<template>
  <input
    v-bind="$attrs"
    :id="id"
    type="checkbox"
    :checked="modelValue"
    :class="
      cn(
        'size-4 rounded border-input accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring cursor-pointer',
        $props.class,
      )
    "
    @change="onChange"
  />
</template>
