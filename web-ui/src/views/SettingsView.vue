<template>
  <div class="space-y-6">
    <h2 class="text-xl font-bold text-gray-800">系统设置</h2>

    <div v-if="loading" class="flex justify-center py-20">
      <svg class="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none" />
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
    </div>

    <template v-else>
      <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <div class="flex items-center justify-between mb-4">
          <div>
            <h3 class="text-base font-semibold text-gray-800">AI 连接配置</h3>
            <p class="text-xs text-gray-400 mt-1">配置 AI 评分服务的连接参数。提示词模板在
              <router-link to="/scoring-settings" class="text-primary-600 hover:underline">评分配置 → AI评分</router-link>
              中设置。
            </p>
          </div>
          <label class="flex items-center gap-2 cursor-pointer">
            <span class="text-sm text-gray-600">{{ aiConfig.enabled ? '已启用' : '已关闭' }}</span>
            <input
              type="checkbox"
              v-model="aiConfig.enabled"
              class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
            />
          </label>
        </div>

        <div class="space-y-4">
          <div>
            <label class="block text-sm text-gray-600 mb-1">API Base URL</label>
            <input
              v-model="aiConfig.api_base"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
              placeholder="https://api.siliconflow.cn/v1"
            />
          </div>
          <div>
            <label class="block text-sm text-gray-600 mb-1">API Key</label>
            <div class="relative">
              <input
                v-model="aiConfig.api_key"
                :type="showApiKey ? 'text' : 'password'"
                class="w-full px-3 py-2 pr-16 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                placeholder="sk-..."
              />
              <button
                @click="showApiKey = !showApiKey"
                class="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-gray-400 hover:text-gray-600"
              >
                {{ showApiKey ? '隐藏' : '显示' }}
              </button>
            </div>
          </div>
          <div>
            <label class="block text-sm text-gray-600 mb-1">模型名称</label>
            <input
              v-model="aiConfig.model"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
              placeholder="deepseek-ai/DeepSeek-V3.2"
            />
          </div>
          <div>
            <label class="block text-sm text-gray-600 mb-1">Temperature: {{ aiConfig.temperature }}</label>
            <input
              v-model.number="aiConfig.temperature"
              type="range"
              min="0"
              max="1"
              step="0.1"
              class="w-full accent-primary-600"
            />
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-sm text-gray-600 mb-1">批次大小</label>
              <input
                v-model.number="aiConfig.batch_size"
                type="number"
                min="1"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
              />
            </div>
            <div>
              <label class="block text-sm text-gray-600 mb-1">超时(秒)</label>
              <input
                v-model.number="aiConfig.timeout"
                type="number"
                min="10"
                class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
              />
            </div>
          </div>
          <div class="flex gap-6">
            <label class="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                v-model="aiConfig.cache_enabled"
                class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
              />
              <span class="text-sm text-gray-600">启用缓存</span>
            </label>
            <label class="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                v-model="aiConfig.mock_mode"
                class="w-4 h-4 text-primary-600 rounded border-gray-300 focus:ring-primary-500"
              />
              <span class="text-sm text-gray-600">模拟模式</span>
            </label>
          </div>
        </div>

        <div class="flex justify-end gap-3 mt-4 pt-4 border-t border-gray-100">
          <button
            @click="testConnection"
            :disabled="testing"
            class="px-4 py-2 border border-gray-300 text-sm rounded-lg text-gray-600 hover:bg-gray-50 transition-colors disabled:opacity-50"
          >
            {{ testing ? '测试中...' : '测试连接' }}
          </button>
          <button
            @click="saveAI"
            :disabled="saving"
            class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {{ saving ? '保存中...' : '保存 AI 配置' }}
          </button>
        </div>
      </div>

      <div class="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <h3 class="text-base font-semibold text-gray-800 mb-4">系统配置</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm text-gray-600 mb-1">后端地址</label>
            <div class="flex gap-3">
              <input
                v-model="backendUrl"
                type="text"
                class="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
                placeholder="http://localhost:8000"
              />
              <button
                @click="saveBackendUrl"
                class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors"
              >
                保存
              </button>
            </div>
          </div>

          <div class="border-t border-gray-100 pt-4">
            <label class="block text-sm text-gray-600 mb-1">招呼消息模板</label>
            <textarea
              v-model="greetingTemplate"
              rows="4"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none"
              placeholder="请输入招呼消息模板，可使用 {name}、{job} 等占位符"
            ></textarea>
          </div>
        </div>

        <div class="flex justify-end mt-4 pt-4 border-t border-gray-100">
          <button
            @click="saveSystemSettings"
            :disabled="saving"
            class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {{ saving ? '保存中...' : '保存系统配置' }}
          </button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { getSetting, updateSetting } from '../api/settings'
import { useToast } from '../composables/toast'
import type { AIConfig } from '../types'

const loading = ref(true)
const saving = ref(false)
const testing = ref(false)
const showApiKey = ref(false)
const backendUrl = ref('http://localhost:8000')
const greetingTemplate = ref('')
const toast = useToast()

const aiConfig = reactive<AIConfig>({
  enabled: false,
  provider: 'deepseek',
  api_base: 'https://api.siliconflow.cn/v1',
  model: 'deepseek-ai/DeepSeek-V3.2',
  api_key: '',
  temperature: 0.3,
  max_tokens: 1000,
  batch_size: 5,
  timeout: 240,
  max_retries: 3,
  cache_enabled: false,
  mock_mode: false,
  prompts: { job_title: '', work_experience: '', hard_skills: '' },
})

function saveBackendUrl() {
  localStorage.setItem('api_base_url', backendUrl.value)
  toast.show('后端地址已保存', 'success')
}

async function loadSettings() {
  loading.value = true
  try {
    const stored = localStorage.getItem('api_base_url')
    if (stored) backendUrl.value = stored

    const aiData = await getSetting('ai_config')
    if (aiData && typeof aiData === 'object') {
      const cfg = aiData as Record<string, any>
      Object.assign(aiConfig, {
        enabled: cfg.enabled ?? false,
        provider: cfg.provider ?? 'deepseek',
        api_base: cfg.api_base ?? '',
        model: cfg.model ?? '',
        api_key: cfg.api_key ?? '',
        temperature: cfg.temperature ?? 0.3,
        max_tokens: cfg.max_tokens ?? 1000,
        batch_size: cfg.batch_size ?? 5,
        timeout: cfg.timeout ?? 240,
        max_retries: cfg.max_retries ?? 3,
        cache_enabled: cfg.cache_enabled ?? false,
        mock_mode: cfg.mock_mode ?? false,
        prompts: cfg.prompts
          ? { ...cfg.prompts }
          : { job_title: '', work_experience: '', hard_skills: '' },
      })
    }

    const greetingData = await getSetting('greeting_template')
    if (typeof greetingData === 'string') {
      greetingTemplate.value = greetingData
    }
  } catch {
    // use defaults
  } finally {
    loading.value = false
  }
}

async function saveAI() {
  saving.value = true
  try {
    const payload = { ...aiConfig, prompts: { ...aiConfig.prompts } }
    await updateSetting('ai_config', payload)

    const currentRules: any = (await getSetting('scoring_rules')) || {}
    currentRules.ai_config = { ...aiConfig, prompts: { ...aiConfig.prompts } }
    await updateSetting('scoring_rules', currentRules)

    toast.show('AI 配置已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

async function saveSystemSettings() {
  saving.value = true
  try {
    await updateSetting('greeting_template', greetingTemplate.value)
    toast.show('系统配置已保存', 'success')
  } catch (e: any) {
    toast.show(e.message || '保存失败', 'error')
  } finally {
    saving.value = false
  }
}

async function testConnection() {
  testing.value = true
  try {
    const res = await fetch(`${aiConfig.api_base.replace(/\/+$/, '')}/models`, {
      headers: aiConfig.api_key ? { Authorization: `Bearer ${aiConfig.api_key}` } : {},
      signal: AbortSignal.timeout(10000),
    })
    if (res.ok) {
      toast.show('连接成功', 'success')
    } else {
      toast.show(`连接失败: HTTP ${res.status}`, 'error')
    }
  } catch (e: any) {
    toast.show(`连接失败: ${e.message}`, 'error')
  } finally {
    testing.value = false
  }
}

onMounted(loadSettings)
</script>
