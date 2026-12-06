import { createApp } from 'vue'
import App from './App.vue'
import './assets/estilos.css'
import { rutas } from './router/rutas.js'

createApp(App).use(rutas).mount('#app')
