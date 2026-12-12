import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('@/views/HomeView.vue'), meta: { title: '首页' } },
    { path: '/search', name: 'search', component: () => import('@/views/SearchView.vue'), meta: { title: '搜索' } },
    { path: '/cuisines', name: 'cuisines', component: () => import('@/views/CuisinesView.vue'), meta: { title: '菜系' } },
    {
      path: '/cuisines/:id',
      name: 'cuisine-detail',
      component: () => import('@/views/CuisineDetailView.vue'),
      meta: { title: '菜系详情' }
    },
    { path: '/dishes/:id', name: 'dish', component: () => import('@/views/DishView.vue'), meta: { title: '菜品详情' } },
    { path: '/fridge', name: 'fridge', component: () => import('@/views/FridgeView.vue'), meta: { title: '冰箱做菜' } },
    { path: '/passport', name: 'passport', component: () => import('@/views/PassportView.vue'), meta: { title: '美食护照' } },
    { path: '/ask', name: 'ask', component: () => import('@/views/AskView.vue'), meta: { title: '美食问答' } },
    { path: '/:pathMatch(.*)*', redirect: '/' }
  ],
  scrollBehavior() {
    return { top: 0 }
  }
})

router.afterEach((to) => {
  const title = (to.meta.title as string) ?? ''
  document.title = title ? `${title} · 日食记美食护照` : '日食记 · 美食护照'
})

export default router