import { ref } from 'vue'

export type ToastVariant = 'default' | 'success' | 'error' | 'info' | 'warning'

export interface ToastItem {
  id: number
  title: string
  description?: string
  variant: ToastVariant
}

const toasts = ref<ToastItem[]>([])
let nextId = 1

export function useToast() {
  function toast(options: {
    title: string
    description?: string
    variant?: ToastVariant
    duration?: number
  }) {
    const id = nextId++
    const item: ToastItem = {
      id,
      title: options.title,
      description: options.description,
      variant: options.variant ?? 'default',
    }
    toasts.value.push(item)

    const duration = options.duration ?? 3500
    if (duration > 0) {
      window.setTimeout(() => dismiss(id), duration)
    }
  }

  function dismiss(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  return {
    toasts,
    toast,
    dismiss,
  }
}
