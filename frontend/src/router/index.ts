import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'landing', component: () => import('../pages/Landing.vue') },
    { path: '/dashboard', name: 'dashboard', component: () => import('../pages/Dashboard.vue') },
    { path: '/login', name: 'login', component: () => import('../pages/Login.vue') },
  ],
})

export default router
