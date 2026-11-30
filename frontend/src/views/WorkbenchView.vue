<template>
  <section class="page" :data-module="meta.key">
    <header class="page-head">
      <div>
        <h2>{{ meta.name }}</h2>
        <p class="page-desc">{{ meta.desc }}</p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记{{ meta.entity }}
        </button>
        <button class="btn" data-testid="export" type="button" @click="exportRows">
          导出{{ meta.name }}清单
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article v-for="item in stats" :key="item.label" class="stat-card">
        <span class="stat-label">{{ item.label }}</span>
        <strong class="stat-value">{{ item.value }}</strong>
      </article>
    </div>

    <p class="status-legend">
      <span v-for="item in statusSummary" :key="item.status" class="legend-item">
        {{ item.status }}：{{ item.count }}
      </span>
    </p>

    <!-- 交接班上下文：刷新或换班回到页面后仍能看到本次提交的回执/阻塞原因 -->
    <section
      v-if="feedback"
      class="feedback-panel"
      :class="feedback.ok ? 'feedback-ok' : 'feedback-error'"
      data-testid="action-feedback"
    >
      <header class="feedback-head">
        <strong>{{ feedback.ok ? '本次提交已办结' : '本次提交未办结' }}</strong>
        <span class="feedback-time">{{ feedback.at }}</span>
        <button class="link" type="button" data-testid="dismiss-feedback" @click="clearFeedback">关闭</button>
      </header>
      <p class="feedback-message" data-testid="action-message">{{ feedback.message }}</p>
      <dl v-if="feedback.receipt" class="receipt" data-testid="approval-receipt">
        <div>
          <dt>回执编号</dt>
          <dd data-testid="receipt-id">{{ feedback.receipt.receipt_id }}</dd>
        </div>
        <div>
          <dt>采用评估编号</dt>
          <dd data-testid="receipt-eval-no">{{ feedback.receipt.评估编号 }}</dd>
        </div>
        <div>
          <dt>审批时病害程度</dt>
          <dd data-testid="receipt-severity">{{ feedback.receipt.受损程度 }}</dd>
        </div>
        <div>
          <dt>回执状态</dt>
          <dd data-testid="receipt-status">{{ feedback.receipt.status }}</dd>
        </div>
      </dl>
      <p v-if="feedback.related && feedback.related.eval_id" class="feedback-link">
        退回待办的评估：
        <RouterLink
          :to="`/condition_eval?eval=${feedback.related.eval_id}`"
          data-testid="back-to-eval"
        >
          {{ feedback.related.评估编号 || `评估 ${feedback.related.eval_id}` }}（{{ feedback.related.reason }}）
        </RouterLink>
      </p>
    </section>

    <!-- 修复方案页：评估待办与方案审批回执，与审批认同一份确认依据 -->
    <section v-if="meta.key === 'restoration_plan'" class="todo-grid">
      <article class="side-panel">
        <header class="side-head">
          <strong>病害评估待办</strong>
          <span class="muted">补充检测退回的评估可从这里继续办理</span>
        </header>
        <ul v-if="evalTodos.length" class="todo-list" data-testid="eval-pending">
          <li v-for="item in evalTodos" :key="item.eval_id">
            <RouterLink :to="`/condition_eval?eval=${item.eval_id}`" data-testid="pending-eval-link">
              {{ item.评估编号 }}
            </RouterLink>
            <span>{{ item.文物名称 }} · {{ item.受损程度 }} · {{ item.status }}</span>
            <span class="muted">{{ item.reason }}</span>
          </li>
        </ul>
        <p v-else class="empty-note">暂无需要补核的评估</p>
      </article>
      <article class="side-panel">
        <header class="side-head">
          <strong>方案审批回执</strong>
          <span class="muted">回执冻结审批时看到的评估编号与病害程度</span>
        </header>
        <table v-if="receiptRows.length" class="mini-table" data-testid="receipt-table">
          <thead>
            <tr>
              <th>方案编号</th>
              <th>回执编号</th>
              <th>采用评估</th>
              <th>审批时病害程度</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in receiptRows" :key="`${item.planId}-${item.receiptId}`">
              <td>{{ item.planNo }}</td>
              <td>{{ item.receiptId }}</td>
              <td>{{ item.evalNo }}</td>
              <td>{{ item.severity }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="empty-note">暂无已办结的方案审批回执</p>
      </article>
    </section>

    <form class="filter-bar" @submit.prevent="reload">
      <label v-for="field in filterFields" :key="field" class="filter-item">
        <span>{{ field }}</span>
        <input v-model="filters[field]" :data-testid="`filter-${field}`" :placeholder="`按${field}检索`" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <table class="data-table">
      <thead>
        <tr>
          <th v-for="column in meta.fields" :key="column">{{ column }}</th>
          <th>当前状态</th>
          <th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="row in rows"
          :key="String(row.id)"
          :data-testid="`row-${row.id}`"
          :data-status="String(row.status)"
          :class="{ 'row-highlight': highlightedId === Number(row.id) }"
        >
          <td v-for="column in meta.fields" :key="column">{{ row[column] ?? '—' }}</td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <button
              v-for="action in meta.actions"
              :key="action"
              class="link"
              type="button"
              :data-testid="`action-${row.id}-${action}`"
              :disabled="busyKey !== ''"
              @click="runAction(action, row)"
            >
              {{ busyKey === `${row.id}-${action}` ? '处理中…' : action }}
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="meta.fields.length + 2" class="empty-state">
            暂无{{ meta.name }}数据，可先登记{{ meta.entity }}
          </td>
        </tr>
      </tbody>
    </table>

    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记{{ meta.entity }}</h3>
        <label v-for="field in meta.fields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="creating">
            {{ creating ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <footer class="page-foot">
      <span>共 {{ total }} 条{{ meta.name }}记录</span>
      <span v-if="errorMessage" class="error-text">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import {
  createEntry,
  downloadEntries,
  listEntries,
  moduleMeta,
  runAction as applyAction,
} from '@/api/backend-service'
import { fetchJson } from '@/api/client'
import type { ActionResult, EntryRow, ModuleMeta } from '@/data/types'

const props = defineProps<{ moduleKey: string }>()
const route = useRoute()

const meta = computed<ModuleMeta>(() => moduleMeta(props.moduleKey))
const rows = ref<EntryRow[]>([])
const total = ref(0)
const errorMessage = ref('')
const filters = ref<Record<string, string>>({})
const filterFields = computed(() => meta.value.fields.slice(0, 3))
const showCreate = ref(false)
const creating = ref(false)
const createValues = ref<Record<string, string>>({})
const busyKey = ref('')
const highlightedId = computed(() => {
  const value = Number(route.query.eval ?? route.query.plan ?? 0)
  return Number.isFinite(value) ? value : 0
})

type Feedback = {
  ok: boolean
  message: string
  at: string
  receipt?: ActionResult['receipt']
  related?: ActionResult['related']
  module?: string
}

const feedback = ref<Feedback | null>(null)

const stats = computed(() => [
  { label: meta.value.metrics[0], value: total.value },
  { label: meta.value.metrics[1], value: rows.value.filter((row) => row.status === meta.value.statuses[1]).length },
  {
    label: meta.value.metrics[2],
    value: rows.value.filter((row) => row.status === meta.value.statuses[meta.value.statuses.length - 1]).length,
  },
])
const statusSummary = computed(() =>
  meta.value.statuses.map((status) => ({
    status,
    count: rows.value.filter((row) => String(row.status) === status).length,
  })),
)

type EvalTodo = {
  eval_id: number
  评估编号: string
  文物名称: string
  受损程度: string
  status: string
  reason: string
}

const evalTodos = ref<EvalTodo[]>([])
const receiptRows = computed(() =>
  rows.value
    .filter((row) => row['审批回执'])
    .map((row) => ({
      planId: String(row.id),
      planNo: String(row['方案编号'] ?? ''),
      receiptId: String(row['审批回执']),
      evalNo: String(row['依据评估编号'] ?? ''),
      severity: String(row['审批时受损程度'] ?? ''),
    })),
)

const FEEDBACK_KEY = (key: string) => `restoration-workbench:feedback:${key}`

function loadStoredFeedback(key: string) {
  try {
    const raw = sessionStorage.getItem(FEEDBACK_KEY(key))
    feedback.value = raw ? (JSON.parse(raw) as Feedback) : null
  } catch {
    feedback.value = null
  }
}

function saveFeedback() {
  try {
    if (feedback.value) {
      sessionStorage.setItem(FEEDBACK_KEY(meta.value.key), JSON.stringify(feedback.value))
    } else {
      sessionStorage.removeItem(FEEDBACK_KEY(meta.value.key))
    }
  } catch {
    // 浏览器禁用 sessionStorage 时不影响页面处理
  }
}

function clearFeedback() {
  feedback.value = null
  saveFeedback()
}

function resetFilters() {
  filters.value = {}
  void reload()
}

async function exportRows() {
  errorMessage.value = ''
  try {
    await downloadEntries(meta.value.key, filters.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '导出失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(meta.value.fields.map((field) => [field, '']))
  errorMessage.value = ''
  showCreate.value = true
}

async function submitCreate() {
  creating.value = true
  errorMessage.value = ''
  try {
    const result = await createEntry(meta.value.key, createValues.value)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '登记失败'
  } finally {
    creating.value = false
  }
}

async function runAction(action: string, row: EntryRow) {
  const key = `${row.id}-${action}`
  if (busyKey.value) return
  busyKey.value = key
  errorMessage.value = ''
  try {
    const result = await applyAction(meta.value.key, Number(row.id), action)
    feedback.value = {
      ok: result.ok,
      message: result.message,
      at: new Date().toLocaleString(),
      receipt: result.receipt ?? undefined,
      related: result.related ?? undefined,
      module: meta.value.key,
    }
    saveFeedback()
    if (!result.ok) throw new Error(result.message)
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  } finally {
    busyKey.value = ''
  }
}

async function loadEvalTodos() {
  if (meta.value.key !== 'restoration_plan') {
    evalTodos.value = []
    return
  }
  try {
    const payload = await fetchJson<{ items: EvalTodo[] }>('/api/cross/eval-pending')
    evalTodos.value = payload.items
  } catch {
    evalTodos.value = []
  }
}

async function reload() {
  errorMessage.value = ''
  try {
    const payload = await listEntries(meta.value.key, filters.value)
    rows.value = payload.items
    total.value = payload.total
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '业务列表读取失败'
  }
  await loadEvalTodos()
}

watch(
  () => props.moduleKey,
  async (key) => {
    filters.value = {}
    showCreate.value = false
    loadStoredFeedback(key)
    await reload()
  },
)

onMounted(async () => {
  loadStoredFeedback(meta.value.key)
  await reload()
})
</script>
