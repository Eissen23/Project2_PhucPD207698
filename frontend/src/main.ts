import { createPinia } from 'pinia'
import { createApp } from 'vue'
import { vPermission } from '@/directives/permission'
import App from './App.vue'
import router from './router'
import './style.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.directive('permission', vPermission)

app.mount('#app')
