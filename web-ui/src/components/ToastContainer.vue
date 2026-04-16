<template>
  <Teleport to="body">
    <div class="fixed top-4 right-4 z-[9999] flex flex-col gap-2 pointer-events-none">
      <TransitionGroup name="toast">
        <div
          v-for="t in toasts"
          :key="t.id"
          :class="[
            'pointer-events-auto px-4 py-3 rounded-lg text-sm shadow-lg border max-w-sm flex items-start gap-2',
            typeClass(t.type),
          ]"
        >
          <span class="shrink-0 text-base leading-5">{{ typeIcon(t.type) }}</span>
          <span class="whitespace-pre-line">{{ t.text }}</span>
          <button @click="remove(t.id)" class="shrink-0 ml-auto opacity-60 hover:opacity-100">&times;</button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { useToast } from '../composables/toast'

const { toasts, remove } = useToast()

function typeClass(type: string) {
  return {
    success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    error: 'bg-red-50 text-red-700 border-red-200',
    info: 'bg-blue-50 text-blue-700 border-blue-200',
  }[type] || 'bg-gray-50 text-gray-700 border-gray-200'
}

function typeIcon(type: string) {
  return { success: '✓', error: '✕', info: 'ℹ' }[type] || 'ℹ'
}
</script>

<style scoped>
.toast-enter-active { transition: all .25s ease-out; }
.toast-leave-active { transition: all .2s ease-in; }
.toast-enter-from { opacity: 0; transform: translateX(40px); }
.toast-leave-to { opacity: 0; transform: translateX(40px); }
</style>
