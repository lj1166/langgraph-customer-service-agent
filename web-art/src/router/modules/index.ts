import { AppRouteRecord } from '@/types/router'

export const routeModules: AppRouteRecord[] = [
  {
    path: '/stage',
    name: 'Stage',
    component: '/stage',
    meta: { title: '双窗演示', icon: 'ri:layout-column-line', keepAlive: false, fixedTab: true }
  },
  {
    path: '/flow',
    name: 'Flow',
    component: '/flow',
    meta: { title: '工作流画布', icon: 'ri:flow-chart', keepAlive: false, fixedTab: true }
  },
  {
    path: '/kb',
    name: 'Kb',
    component: '/kb',
    meta: { title: '知识库', icon: 'ri:book-open-line', keepAlive: false, fixedTab: true }
  },
  {
    path: '/monitor',
    name: 'Monitor',
    component: '/index/index',
    meta: { title: '运行监控', icon: 'ri:bar-chart-box-line' },
    children: [
      { path: 'qa', name: 'MonitorQa', component: '/monitor/qa', meta: { title: '问答监控', icon: 'ri:chat-check-line', keepAlive: false } },
      { path: 'api', name: 'MonitorApi', component: '/monitor/api', meta: { title: '接口监控', icon: 'ri:plug-line', keepAlive: false } },
      { path: 'kb', name: 'MonitorKb', component: '/monitor/kb', meta: { title: '知识库监控', icon: 'ri:book-marked-line', keepAlive: false } }
    ]
  }
]
