<template>
  <span :class="['inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold', colorClass]">
    {{ grade }} {{ displayScore }}
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { ResumeScore } from '../types'
import { getGradeColor } from '../types'

const props = defineProps<{
  score: ResumeScore | number | null
  grade: string
}>()

const displayScore = computed(() => {
  if (typeof props.score === 'number') return props.score
  if (props.score && typeof props.score === 'object') {
    if (props.score.total_score !== undefined) return props.score.total_score
    if (props.score.total !== undefined) return props.score.total
  }
  return 0
})

const colorClass = computed(() => getGradeColor(props.grade))
</script>
