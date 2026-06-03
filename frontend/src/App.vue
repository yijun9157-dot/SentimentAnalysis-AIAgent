<script setup lang="ts">
import { useRouter } from 'vue-router'
const router = useRouter()
</script>

<template>
  <div class="app-shell">
    <router-view v-slot="{ Component, route }">
      <transition name="page" mode="out-in" appear>
        <component :is="Component" :key="route.path" />
      </transition>
    </router-view>
  </div>
</template>

<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#060918;color:#e2e8f0;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.app-shell{min-height:100dvh}

.page-enter-active{transition:opacity .35s ease,transform .35s ease}
.page-leave-active{transition:opacity .2s ease,transform .2s ease}
.page-enter-from{opacity:0;transform:translateY(12px)}
.page-leave-to{opacity:0;transform:translateY(-8px)}
</style>
