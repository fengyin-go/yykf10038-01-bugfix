<template>
  <section class="page report-audit">
    <header class="page-head">
      <div>
        <h2>年度报告核验</h2>
        <p class="page-desc">
          按报告年份核验审定取数清单：拨付日期属于报告年份的已拨付凭证才计入年度合计，
          其他年份凭证贡献为 0，空日期或非法日期凭证列入待核凭证。
        </p>
      </div>
      <div class="page-actions">
        <RouterLink class="btn ghost" to="/report">返回年度报告列表</RouterLink>
      </div>
    </header>

    <div class="audit-layout">
      <!-- 年度报告列表：核验入口 -->
      <aside class="audit-side">
        <h3>年度报告列表</h3>
        <p v-if="reportsLoading" class="loading">加载中…</p>
        <button
          v-for="report in reports"
          :key="String(report.id)"
          type="button"
          class="audit-report-item"
          :class="{ active: selectedReportId === Number(report.id) }"
          :data-testid="`report-entry-${report.id}`"
          @click="selectReport(Number(report.id))"
        >
          <strong>{{ report['报告年份'] }} 年度报告</strong>
          <span>{{ report['报告类型'] }}</span>
          <span class="report-status">当前状态：{{ report.status }}</span>
        </button>
      </aside>

      <!-- 核验工作区 -->
      <div class="audit-main" v-if="selectedReport">
        <div class="stat-row">
          <article class="stat-card">
            <span class="stat-label">报告年份</span>
            <strong class="stat-value">{{ selectedReport['报告年份'] }}</strong>
          </article>
          <article class="stat-card">
            <span class="stat-label">最新清单拨付合计（万元）</span>
            <strong class="stat-value" data-testid="latest-total">
              {{ latestChecklist ? latestChecklist.allocated_total : '—' }}
            </strong>
          </article>
          <article class="stat-card">
            <span class="stat-label">待核凭证</span>
            <strong class="stat-value">{{ latestChecklist ? latestChecklist.pending_vouchers.length : 0 }}</strong>
          </article>
          <article class="stat-card">
            <span class="stat-label">其他年份贡献（万元）</span>
            <strong class="stat-value">0</strong>
          </article>
        </div>

        <div class="page-actions audit-toolbar">
          <button
            class="btn primary"
            type="button"
            data-testid="verify-checklist"
            :disabled="busy"
            @click="onCreateChecklist"
          >
            核验审定取数清单
          </button>
          <button
            class="btn"
            type="button"
            data-testid="publish-report"
            :disabled="busy || !latestChecklist || selectedReport.status === '已发布'"
            @click="onPublish(false)"
          >
            审定发布
          </button>
          <button
            class="btn ghost"
            type="button"
            data-testid="publish-retry"
            :disabled="busy || !latestChecklist"
            @click="onPublish(true)"
          >
            模拟回执丢失重送
          </button>
        </div>
        <p v-if="message" class="audit-message" :class="messageKind" data-testid="audit-message">{{ message }}</p>

        <section class="cross-section" v-if="latestChecklist">
          <h3>最新审定取数清单（{{ latestChecklist.checklist_id }}，{{ latestChecklist.status }}）</h3>
          <p>
            生成时间：{{ latestChecklist.created_at }} ｜ 纳入凭证
            {{ latestChecklist.voucher_count }} 笔 ｜ 合计
            {{ latestChecklist.allocated_total }} 万元
          </p>
          <table class="data-table">
            <thead>
              <tr><th>凭证ID</th><th>资金编号</th><th>拨付金额（万元）</th><th>拨付日期</th><th>使用项目</th></tr>
            </thead>
            <tbody>
              <tr v-for="voucher in latestChecklist.included_vouchers" :key="String(voucher.funding_id)">
                <td>{{ voucher.funding_id }}</td>
                <td>{{ voucher['资金编号'] }}</td>
                <td>{{ voucher['拨付金额'] }}</td>
                <td>{{ voucher['拨付日期'] }}</td>
                <td>{{ voucher['使用项目'] }}</td>
              </tr>
            </tbody>
          </table>

          <h4>其他年份凭证（对本报告贡献 0 万元）</h4>
          <table class="data-table">
            <thead>
              <tr><th>凭证ID</th><th>资金编号</th><th>拨付金额（万元）</th><th>拨付日期</th><th>说明</th></tr>
            </thead>
            <tbody>
              <tr v-for="voucher in latestChecklist.other_year_vouchers" :key="String(voucher.funding_id)">
                <td>{{ voucher.funding_id }}</td>
                <td>{{ voucher['资金编号'] }}</td>
                <td>{{ voucher['拨付金额'] }}</td>
                <td>{{ voucher['拨付日期'] }}</td>
                <td>{{ voucher.reason }}</td>
              </tr>
              <tr v-if="!latestChecklist.other_year_vouchers.length">
                <td colspan="5" class="empty-state">无其他年份凭证</td>
              </tr>
            </tbody>
          </table>

          <h4>待核凭证（空日期或非法日期，不计入任一年度合计）</h4>
          <table class="data-table">
            <thead>
              <tr><th>凭证ID</th><th>资金编号</th><th>拨付金额（万元）</th><th>拨付日期</th><th>待核原因</th></tr>
            </thead>
            <tbody>
              <tr v-for="voucher in latestChecklist.pending_vouchers" :key="String(voucher.funding_id)">
                <td>{{ voucher.funding_id }}</td>
                <td>{{ voucher['资金编号'] }}</td>
                <td>{{ voucher['拨付金额'] }}</td>
                <td>{{ voucher['拨付日期'] || '（空）' }}</td>
                <td>{{ voucher.reason }}</td>
              </tr>
              <tr v-if="!latestChecklist.pending_vouchers.length">
                <td colspan="5" class="empty-state">无待核凭证</td>
              </tr>
            </tbody>
          </table>

          <h4 v-if="latestChecklist.duplicate_vouchers.length">重复提交凭证（金额只记一次）</h4>
          <table class="data-table" v-if="latestChecklist.duplicate_vouchers.length">
            <thead>
              <tr><th>凭证ID</th><th>资金编号</th><th>拨付金额（万元）</th><th>说明</th></tr>
            </thead>
            <tbody>
              <tr v-for="voucher in latestChecklist.duplicate_vouchers" :key="String(voucher.funding_id)">
                <td>{{ voucher.funding_id }}</td>
                <td>{{ voucher['资金编号'] }}</td>
                <td>{{ voucher['拨付金额'] }}</td>
                <td>{{ voucher.reason }}</td>
              </tr>
            </tbody>
          </table>
        </section>

        <section class="cross-section">
          <h3>历史核验清单（旧清单可回看）</h3>
          <table class="data-table">
            <thead>
              <tr><th>清单编号</th><th>版本</th><th>状态</th><th>凭证数</th><th>合计（万元）</th><th>生成时间</th></tr>
            </thead>
            <tbody>
              <tr v-for="checklist in checklists" :key="checklist.checklist_id">
                <td>{{ checklist.checklist_id }}</td>
                <td>v{{ checklist.version }}</td>
                <td>{{ checklist.status }}</td>
                <td>{{ checklist.voucher_count }}</td>
                <td>{{ checklist.allocated_total }}</td>
                <td>{{ checklist.created_at }}</td>
              </tr>
              <tr v-if="!checklists.length">
                <td colspan="6" class="empty-state">尚未核验，点击上方按钮生成审定取数清单</td>
              </tr>
            </tbody>
          </table>
        </section>

        <section class="cross-section">
          <h3>发布请求记录（重送可回放实际结果）</h3>
          <table class="data-table">
            <thead>
              <tr><th>请求标识</th><th>结果</th><th>清单</th><th>发布/当前金额（万元）</th><th>时间</th></tr>
            </thead>
            <tbody>
              <tr v-for="record in publishRecords" :key="record.request_id">
                <td>{{ record.request_id }}</td>
                <td :class="record.published ? 'ok-text' : 'warn-text'">{{ record.result }}</td>
                <td>{{ record.checklist_id }}</td>
                <td>{{ record.published ? record.published_total : `${record.checklist_total} → ${record.current_total}` }}</td>
                <td>{{ record.created_at }}</td>
              </tr>
              <tr v-if="!publishRecords.length">
                <td colspan="5" class="empty-state">暂无发布请求</td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>

      <div v-else class="audit-empty">请从左侧年度报告列表选择一份报告进入核验。</div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  createChecklist,
  listEntries,
  loadChecklists,
  loadPublishRecords,
  publishReport,
} from '@/api/backend-service'
import type { EntryRow } from '@/data/types'

const reports = ref<EntryRow[]>([])
const reportsLoading = ref(true)
const selectedReportId = ref<number | null>(null)
const checklists = ref<any[]>([])
const publishRecords = ref<any[]>([])
const busy = ref(false)
const message = ref('')
const messageKind = ref('')
const lastRequestId = ref<string | null>(null)

const selectedReport = computed(() =>
  reports.value.find((report) => Number(report.id) === selectedReportId.value) ?? null,
)
const latestChecklist = computed(() =>
  checklists.value.length ? checklists.value[checklists.value.length - 1] : null,
)

function setMessage(text: string, kind: string) {
  message.value = text
  messageKind.value = kind
}

async function loadReports() {
  reportsLoading.value = true
  try {
    const payload = await listEntries('report', {})
    reports.value = payload.items
  } catch (error) {
    setMessage(error instanceof Error ? error.message : '年度报告加载失败', 'error-text')
  } finally {
    reportsLoading.value = false
  }
}

async function selectReport(reportId: number) {
  selectedReportId.value = reportId
  message.value = ''
  await refreshAuditData()
}

async function refreshAuditData() {
  if (selectedReportId.value === null) return
  const reportId = selectedReportId.value
  const [checklistPayload, recordPayload, reportPayload] = await Promise.all([
    loadChecklists(reportId),
    loadPublishRecords(reportId),
    listEntries('report', {}),
  ])
  checklists.value = checklistPayload.checklists
  publishRecords.value = recordPayload.records
  reports.value = reportPayload.items
}

async function onCreateChecklist() {
  if (selectedReportId.value === null) return
  busy.value = true
  try {
    const result = await createChecklist(selectedReportId.value)
    setMessage(result.message, 'ok-text')
    await refreshAuditData()
  } catch (error) {
    setMessage(error instanceof Error ? error.message : '核验失败', 'error-text')
  } finally {
    busy.value = false
  }
}

async function onPublish(replay: boolean) {
  if (selectedReportId.value === null || !latestChecklist.value) return
  busy.value = true
  try {
    // 首次发布生成请求标识；重送复用同一标识，服务端据此幂等回放。
    if (!replay || !lastRequestId.value) {
      lastRequestId.value = `REQ-WEB-${Date.now()}`
    }
    const result = await publishReport(
      selectedReportId.value,
      latestChecklist.value.checklist_id,
      lastRequestId.value,
    )
    setMessage(result.message, result.ok ? 'ok-text' : 'warn-text')
    await refreshAuditData()
  } catch (error) {
    setMessage(error instanceof Error ? error.message : '审定发布失败', 'error-text')
  } finally {
    busy.value = false
  }
}

onMounted(loadReports)
</script>

<style scoped>
.audit-layout {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 20px;
}
.audit-side {
  border: 1px solid var(--border-color, #d9e2ec);
  border-radius: 10px;
  padding: 14px;
  background: #fff;
}
.audit-report-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  text-align: left;
  border: 1px solid var(--border-color, #d9e2ec);
  border-radius: 8px;
  background: #f8fafc;
  padding: 10px 12px;
  margin-bottom: 10px;
  cursor: pointer;
}
.audit-report-item.active {
  border-color: #2563eb;
  background: #eff6ff;
}
.report-status {
  font-size: 12px;
  color: #64748b;
}
.audit-main {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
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
.audit-empty {
  padding: 40px;
  color: #64748b;
}
.ok-text {
  color: #15803d;
}
.warn-text {
  color: #b45309;
}
</style>
