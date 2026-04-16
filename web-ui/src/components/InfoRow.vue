<template>
  <div class="flex items-center">
    <span class="text-gray-500 min-w-[72px]">{{ label }}</span>
    <span class="text-gray-800 ml-2" :title="displayValue">{{ displayValue }}</span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  label: string
  value?: string | number | null
}>()

const displayValue = computed(() => {
  if (props.value === null || props.value === undefined || props.value === '') return '-'
  return String(props.value)
})
</script>
