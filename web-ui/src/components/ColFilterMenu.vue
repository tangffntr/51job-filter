<template>
  <div class="inline-flex items-center gap-0.5 select-none relative" ref="menuRef">
    <span>{{ title }}</span>
    <button @click.stop="toggleMenu" :class="['p-0.5 rounded transition-colors', hasActiveFilter ? 'text-primary-600' : 'text-gray-300 hover:text-gray-500']">
      <svg class="w-3 h-3" viewBox="0 0 16 16" fill="currentColor"><path d="M1.5 1.5h13l-6.5 8v5l-.5.5-.5-.5v-5z"/></svg>
    </button>

    <div v-if="menuOpen" class="absolute top-full left-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-50 min-w-[140px] py-1" @click.stop>
      <div class="px-3 py-1.5 border-b border-gray-100">
        <div class="flex gap-1">
          <button @click="handleSortAsc" :class="['flex-1 text-[11px] px-2 py-1 rounded transition-colors', currentSort === 'asc' ? 'bg-primary-100 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-100']">
            &#9650; 升序
          </button>
          <button @click="handleSortDesc" :class="['flex-1 text-[11px] px-2 py-1 rounded transition-colors', currentSort === 'desc' ? 'bg-primary-100 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-100']">
            &#9660; 降序
          </button>
        </div>
      </div>

      <div v-if="showGradeSource" class="px-3 py-1.5 border-b border-gray-100">
        <div class="flex gap-1">
          <button @click="setGradeSource('system')" :class="['flex-1 text-[10px] px-2 py-1 rounded transition-colors', gradeSource === 'system' ? 'bg-purple-100 text-purple-700 font-medium' : 'text-gray-500 hover:bg-gray-100']">系统等级</button>
          <button @click="setGradeSource('ai')" :class="['flex-1 text-[10px] px-2 py-1 rounded transition-colors', gradeSource === 'ai' ? 'bg-purple-100 text-purple-700 font-medium' : 'text-gray-500 hover:bg-gray-100']">AI等级</button>
        </div>
      </div>

      <div v-if="filterType === 'select'" class="max-h-[240px] overflow-y-auto">
        <button @click="handleClearFilter" :class="['w-full text-left px-3 py-1.5 text-[11px] transition-colors', !filterValue ? 'bg-primary-50 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-50']">
          (全部)
        </button>
        <button
          v-for="opt in filterOptions" :key="opt.value"
          @click="handleFilter(opt.value)"
          :class="['w-full text-left px-3 py-1.5 text-[11px] transition-colors', filterValue === opt.value ? 'bg-primary-50 text-primary-700 font-medium' : 'text-gray-600 hover:bg-gray-50']"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps<{
  title: string
  sort: 'asc' | 'desc' | 'none'
  filterValue?: string
  filterType?: 'select'
  filterOptions?: { value: string; label: string }[]
  showGradeSource?: boolean
  gradeSource?: string
}>()

const emit = defineEmits<{
  'sort-asc': []
  'sort-desc': []
  'filter': [value: string]
  'clear-filter': []
  'grade-source-change': [value: string]
}>()

const menuOpen = ref(false)
const menuRef = ref<HTMLElement | null>(null)

const currentSort = computed(() => props.sort)
const hasActiveFilter = computed(() => !!props.filterValue)

function toggleMenu() {
  menuOpen.value = !menuOpen.value
}

function handleSortAsc() {
  emit('sort-asc')
  menuOpen.value = false
}

function handleSortDesc() {
  emit('sort-desc')
  menuOpen.value = false
}

function handleFilter(value: string) {
  emit('filter', value)
  menuOpen.value = false
}

function handleClearFilter() {
  emit('clear-filter')
  menuOpen.value = false
}

function setGradeSource(v: string) {
  emit('grade-source-change', v)
}

function handleClickOutside(e: MouseEvent) {
  if (menuRef.value && !menuRef.value.contains(e.target as Node)) {
    menuOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))
</script>
