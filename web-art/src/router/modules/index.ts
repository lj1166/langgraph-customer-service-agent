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
    path: '/board',
    name: 'Board',
    component: '/board',
    meta: { title: '运行看板', icon: 'ri:bar-chart-box-line', keepAlive: false, fixedTab: true }
  }
]
