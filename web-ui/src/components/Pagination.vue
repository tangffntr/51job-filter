<template>
  <div class="flex items-center justify-center gap-2 mt-4">
    <button
      :disabled="currentPage <= 1"
      @click="$emit('update:currentPage', currentPage - 1)"
      class="px-3 py-1.5 text-sm rounded-md border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
    >
      上一页
    </button>

    <template v-for="page in visiblePages" :key="page">
      <span
        v-if="page === '...'"
        class="px-2 text-gray-400"
      >
        ...
      </span>
      <button
        v-else
        @click="$emit('update:currentPage', page as number)"
        :class="[
          'px-3 py-1.5 text-sm rounded-md border transition-colors',
          page === currentPage
            ? 'bg-primary-600 border-primary-600 text-white'
            : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50',
        ]"
      >
        {{ page }}
      </button>
    </template>

    <button
      :disabled="currentPage >= totalPages"
      @click="$emit('update:currentPage', currentPage + 1)"
      class="px-3 py-1.5 text-sm rounded-md border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
    >
      下一页
    </button>

    <span class="text-sm text-gray-500 ml-2">
      共 {{ total }} 条
    </span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  currentPage: number
  totalPages: number
  total: number
}>()

defineEmits<{
  'update:currentPage': [page: number]
}>()

const visiblePages = computed(() => {
  const pages: (number | string)[] = []
  const total = props.totalPages
  const current = props.currentPage

  if (total <= 7) {
    for (let i = 1; i <= total; i++) pages.push(i)
    return pages
  }

  pages.push(1)
  if (current > 3) pages.push('...')

  const start = Math.max(2, current - 1)
  const end = Math.min(total - 1, current + 1)

  for (let i = start; i <= end; i++) pages.push(i)

  if (current < total - 2) pages.push('...')
  pages.push(total)

  return pages
})
</script>
