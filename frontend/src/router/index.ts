import { createRouter, createWebHistory } from 'vue-router'

import CrossDashboard from '@/views/CrossDashboard.vue'
import FundingAuditView from '@/views/FundingAuditView.vue'
import Overview from '@/views/Overview.vue'
import ReportAuditView from '@/views/ReportAuditView.vue'
import WorkbenchView from '@/views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'overview', component: Overview },
    { path: '/cross', name: 'cross-dashboard', component: CrossDashboard },
    { path: '/report/audit', name: 'report-audit', component: ReportAuditView },
    {
      path: '/funding/:fundingId/audit',
      name: 'funding-audit',
      component: FundingAuditView,
      props: true,
    },
    { path: '/:moduleKey', name: 'module', component: WorkbenchView, props: true },
  ],
})

export default router
