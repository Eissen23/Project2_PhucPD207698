import i18next, { type TOptions } from 'i18next'
import { ref } from 'vue'
import en from './locales/en'
import vi from './locales/vi'

export type AppLocale = 'en' | 'vi'

const LOCALE_STORAGE_KEY = 'app_locale'

function resolveInitialLocale(): AppLocale {
  const saved = localStorage.getItem(LOCALE_STORAGE_KEY)
  if (saved === 'en' || saved === 'vi') {
    return saved
  }
  if (typeof navigator !== 'undefined' && navigator.language.toLowerCase().startsWith('vi')) {
    return 'vi'
  }
  return 'en'
}

const initialLocale = resolveInitialLocale()
export const currentLocale = ref<AppLocale>(initialLocale)

if (typeof document !== 'undefined') {
  document.documentElement.lang = initialLocale
}

void i18next.init({
  lng: initialLocale,
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
  resources: {
    en: { translation: en },
    vi: { translation: vi },
  },
})

i18next.on('languageChanged', (lng) => {
  const next: AppLocale = lng === 'vi' ? 'vi' : 'en'
  currentLocale.value = next
  localStorage.setItem(LOCALE_STORAGE_KEY, next)
  if (typeof document !== 'undefined') {
    document.documentElement.lang = next
  }
})

export async function setLocale(locale: AppLocale): Promise<void> {
  await i18next.changeLanguage(locale)
}

export function t(key: string, options?: TOptions): string {
  // Touch reactive ref so Vue templates/computeds re-evaluate on language change.
  void currentLocale.value
  return String(options ? i18next.t(key, options) : i18next.t(key))
}

export function useI18n() {
  return {
    t,
    locale: currentLocale,
    setLocale,
  }
}

export default i18next
