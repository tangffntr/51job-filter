<template>
  <div class="inline-flex items-center gap-0.5 select-none">
    <span>{{ title }}</span>
    <div class="flex flex-col -space-y-1 ml-0.5">
      <button @click="$emit('sort-asc')" :class="['text-[9px] leading-none transition-colors', sort === 'asc' ? 'text-primary-600' : 'text-gray-300 hover:text-gray-500']">&#9650;</button>
      <button @click="$emit('sort-desc')" :class="['text-[9px] leading-none transition-colors', sort === 'desc' ? 'text-primary-600' : 'text-gray-300 hover:text-gray-500']">&#9660;</button>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  sort: 'asc' | 'desc' | 'none'
}>()

defineEmits<{
  'sort-asc': []
  'sort-desc': []
}>()
</script>
