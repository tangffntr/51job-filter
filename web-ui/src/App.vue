<template>
  <router-view v-if="$route.name === 'login' || $route.name === 'change-password'" />
  <div v-else class="min-h-screen bg-gray-100">
    <Header @toggle-sidebar="sidebarOpen = !sidebarOpen" />
    <Sidebar :sidebar-open="sidebarOpen" />
    <div
      v-if="sidebarOpen"
      class="fixed inset-0 bg-black/30 z-20 lg:hidden"
      @click="sidebarOpen = false"
    ></div>
    <main class="lg:ml-64 pt-16 min-h-screen">
      <div class="p-4 sm:p-6">
        <router-view />
      </div>
    </main>
    <ToastContainer />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import Header from './components/Header.vue'
import Sidebar from './components/Sidebar.vue'
import ToastContainer from './components/ToastContainer.vue'

const sidebarOpen = ref(false)
</script>
