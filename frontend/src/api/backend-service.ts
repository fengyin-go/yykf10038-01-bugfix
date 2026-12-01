import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type { ActionResult, EntryRow, OverviewResult, PageResult } from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}?${query}`)
  if (!response.ok) throw new Error('业务数据读取失败')
  return await response.json()
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

// --- 跨模块联动 API ---

export async function loadCrossDashboard(): Promise<any> {
  const response = await request('/api/cross/dashboard')
  if (!response.ok) throw new Error('跨模块看板读取失败')
  return await response.json()
}

export async function loadRouteObservations(routeId: number): Promise<any> {
  const response = await request(`/api/cross/route/${routeId}/observations`)
  if (!response.ok) throw new Error('路线关联观测加载失败')
  return await response.json()
}

export async function loadRouteIllegalClues(routeId: number): Promise<any> {
  const response = await request(`/api/cross/route/${routeId}/illegal-clues`)
  if (!response.ok) throw new Error('路线关联线索加载失败')
  return await response.json()
}

export async function loadReportSummary(reportId: number): Promise<any> {
  const response = await request(`/api/cross/report/${reportId}/summary`)
  if (!response.ok) throw new Error('报告汇总加载失败')
  return await response.json()
}

// --- 年度核验取数 API ---

export async function createChecklist(reportId: number): Promise<any> {
  const response = await request(`/api/audit/reports/${reportId}/checklists`, { method: 'POST' })
  return await response.json()
}

export async function loadChecklists(reportId: number): Promise<any> {
  const response = await request(`/api/audit/reports/${reportId}/checklists`)
  if (!response.ok) throw new Error('核验清单加载失败')
  return await response.json()
}

export async function publishReport(
  reportId: number,
  checklistId: string,
  requestId: string | null,
): Promise<any> {
  const response = await request(`/api/audit/reports/${reportId}/publish`, {
    method: 'POST',
    body: JSON.stringify({ checklist_id: checklistId, request_id: requestId }),
  })
  return await response.json()
}

export async function loadPublishRecords(reportId: number): Promise<any> {
  const response = await request(`/api/audit/reports/${reportId}/publish-records`)
  if (!response.ok) throw new Error('发布记录加载失败')
  return await response.json()
}

export async function loadFundingAuditEntry(fundingId: number): Promise<any> {
  const response = await request(`/api/audit/funding/${fundingId}/audit-entry`)
  if (!response.ok) throw new Error('审定入口加载失败')
  return await response.json()
}

export async function submitFundingVoucher(
  fundingId: number,
  requestId: string | null,
): Promise<any> {
  const response = await request(`/api/audit/funding/${fundingId}/submit`, {
    method: 'POST',
    body: JSON.stringify({ request_id: requestId }),
  })
  return await response.json()
}

export async function requestSupplement(
  fundingId: number,
  reportId: number,
  reason: string,
): Promise<any> {
  const response = await request(`/api/audit/funding/${fundingId}/supplement`, {
    method: 'POST',
    body: JSON.stringify({ report_id: reportId, reason }),
  })
  return await response.json()
}

export async function loadSupplements(reportId?: number): Promise<any> {
  const query = reportId ? `?report_id=${reportId}` : ''
  const response = await request(`/api/audit/supplements${query}`)
  if (!response.ok) throw new Error('补审申请加载失败')
  return await response.json()
}

export async function reviewSupplement(supplementId: string): Promise<any> {
  const response = await request(`/api/audit/supplements/${supplementId}/review`, {
    method: 'POST',
  })
  return await response.json()
}
