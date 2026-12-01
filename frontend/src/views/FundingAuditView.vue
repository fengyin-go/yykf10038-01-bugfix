<template>
  <section class="page funding-audit">
    <header class="page-head">
      <div>
        <h2>资金凭证审定入口</h2>
        <p class="page-desc">
          追查该笔拨付对应的审定取数清单；尚未进入清单时显示等待补审，可由出纳发起补审。
        </p>
      </div>
      <div class="page-actions">
        <RouterLink class="btn ghost" to="/funding">返回资金使用</RouterLink>
      </div>
    </header>

    <div v-if="loading" class="loading">加载中…</div>
    <div v-else-if="errorMessage" class="error-text">{{ errorMessage }}</div>

    <template v-else-if="entry">
      <div class="stat-row">
        <article class="stat-card">
          <span class="stat-label">资金编号</span>
          <strong class="stat-value">{{ entry['资金编号'] }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">凭证ID</span>
          <strong class="stat-value">{{ entry.funding_id }}</strong>
        </article>
        <article class="stat-card">
          <span class="stat-label">审定状态</span>
          <strong class="stat-value" :data-testid="`audit-state-${entry.funding_id}`">
            {{ entry.audit_state }}
          </strong>
        </article>
      </div>

      <div class="page-actions audit-toolbar">
        <button
          class="btn primary"
          type="button"
          data-testid="submit-voucher"
          :disabled="busy"
          @click="onSubmit(false)"
        >
          重新提交拨付（同号回执重试）
        </button>
        <button
          class="btn"
          type="button"
          data-testid="supplement-request"
          :disabled="busy"
          @click="onSupplement"
        >
          发起补审
        </button>
      </div>
      <p v-if="message" class="audit-message" :class="messageKind" data-testid="funding-audit-message">
        {{ message }}
      </p>

      <section class="cross-section">
        <h3>对应的审定取数清单</h3>
        <table class="data-table" v-if="entry.checklists.length">
          <thead>
            <tr><th>清单编号</th><th>报告ID</th><th>年度</th><th>版本</th><th>清单状态</th><th>清单合计（万元）</th></tr>
          </thead>
          <tbody>
            <tr v-for="item in entry.checklists" :key="item.checklist_id">
              <td>{{ item.checklist_id }}</td>
              <td>{{ item.report_id }}</td>
              <td>{{ item.year }}</td>
              <td>v{{ item.version }}</td>
              <td>{{ item.status }}</td>
              <td>{{ item.allocated_total }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="empty-state">该凭证尚未进入任何审定取数清单，正在等待补审。</p>
      </section>

      <section class="cross-section">
        <h3>在途补审申请</h3>
        <table class="data-table" v-if="entry.pending_supplements.length">
          <thead>
            <tr><th>补审编号</th><th>报告ID</th><th>状态</th><th>原因</th><th>发起时间</th></tr>
          </thead>
          <tbody>
            <tr v-for="item in entry.pending_supplements" :key="item.supplement_id">
              <td>{{ item.supplement_id }}</td>
              <td>{{ item.report_id }}</td>
              <td>{{ item.status }}</td>
              <td>{{ item.reason }}</td>
              <td>{{ item.created_at }}</td>
            </tr>
          </tbody>
        </table>
        <p v-else class="empty-state">暂无在途补审申请。</p>
      </section>
    </template>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  listEntries,
  loadFundingAuditEntry,
  requestSupplement,
  submitFundingVoucher,
} from '@/api/backend-service'

const props = defineProps<{ fundingId: string }>()

const entry = ref<any>(null)
const loading = ref(true)
const busy = ref(false)
const errorMessage = ref('')
const message = ref('')
const messageKind = ref('')
const requestId = ref<string | null>(null)

function setMessage(text: string, kind: string) {
  message.value = text
  messageKind.value = kind
}

async function loadEntry() {
  loading.value = true
  errorMessage.value = ''
  try {
    const result = await loadFundingAuditEntry(Number(props.fundingId))
    entry.value = result.entry
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '审定入口加载失败'
  } finally {
    loading.value = false
  }
}

async function resolveReportId(): Promise<number | null> {
  const payload = await listEntries('report', {})
  const target = payload.items.find((report) => String(report['报告年份']) === '2025')
  return target ? Number(target.id) : payload.items.length ? Number(payload.items[0].id) : null
}

async function onSubmit(replay: boolean) {
  busy.value = true
  try {
    if (!replay || !requestId.value) {
      requestId.value = `VOUCHER-WEB-${Date.now()}`
    }
    const result = await submitFundingVoucher(Number(props.fundingId), requestId.value)
    setMessage(result.message, result.record.duplicate ? 'warn-text' : 'ok-text')
    await loadEntry()
  } catch (error) {
    setMessage(error instanceof Error ? error.message : '提交失败', 'error-text')
  } finally {
    busy.value = false
  }
}

async function onSupplement() {
  busy.value = true
  try {
    const reportId = await resolveReportId()
    if (reportId === null) {
      setMessage('没有可用的年度报告，无法发起补审', 'error-text')
      return
    }
    const result = await requestSupplement(
      Number(props.fundingId),
      reportId,
      '同号入账回执迟到，申请补审该笔拨付',
    )
    setMessage(result.message, 'ok-text')
    await loadEntry()
  } catch (error) {
    setMessage(error instanceof Error ? error.message : '补审发起失败', 'error-text')
  } finally {
    busy.value = false
  }
}

onMounted(loadEntry)
</script>

<style scoped>
.audit-toolbar {
  margin: 4px 0;
}
.audit-message {
  padding: 8px 12px;
  border-radius: 8px;
  background: #f1f5f9;
}
.audit-message.ok-text {
  color: #15803d;
}
.audit-message.warn-text {
  color: #b45309;
}
.audit-message.error-text {
  color: #b91c1c;
}
</style>
