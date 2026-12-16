import type { Directive, DirectiveBinding } from 'vue'
import { hasAnyPermission, hasPermission, type Permission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

type PermissionValue = Permission | Permission[]

function evaluate(el: HTMLElement, binding: DirectiveBinding<PermissionValue>) {
  const auth = useAuthStore()
  const value = binding.value

  const allowed = Array.isArray(value)
    ? hasAnyPermission(auth.user, auth.detail, value)
    : hasPermission(auth.user, auth.detail, value)

  if (!allowed) {
    el.style.display = 'none'
    el.setAttribute('aria-hidden', 'true')
  } else {
    el.style.display = ''
    el.removeAttribute('aria-hidden')
  }
}

export const vPermission: Directive<HTMLElement, PermissionValue> = {
  mounted: evaluate,
  updated: evaluate,
}
