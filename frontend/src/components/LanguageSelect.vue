<script setup lang="ts">
import Select from '@/components/ui/Select.vue'
import { useI18n, type AppLocale } from '@/i18n'

const { t, locale, setLocale } = useI18n()

function onLocaleChange(value: string) {
  if (value === 'en' || value === 'vi') {
    void setLocale(value as AppLocale)
  }
}
</script>

<template>
  <Select
    :model-value="locale"
    :aria-label="t('layout.languageLabel')"
    class="h-8 w-auto min-w-[115px] text-xs"
    @update:model-value="onLocaleChange"
  >
    <option value="en">{{ t('common.english') }}</option>
    <option value="vi">{{ t('common.vietnamese') }}</option>
  </Select>
</template>
