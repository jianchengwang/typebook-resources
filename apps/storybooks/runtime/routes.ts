import type {Router} from 'vue-router'
function bookRoutes(companion:boolean):import('vue-router').RouteRecordRaw[]{
  const base=companion?'/companion/books':'/apps/:slug/books'
  const shelf=companion?'companion-books':'storybooks'
  const book=companion?'companion-book':'storybook-book'
  const meta={title:'Storybooks - TypeBook Fun'}
  return [
    {path:base,name:shelf,component:()=>import('./views/StorybookShelf.vue'),meta},
    {path:base+'/:bookId',name:book,component:()=>import('./views/Storybooks.vue'),props:true,meta},
    {path:base+'/:bookId/:pageId',name:companion?'companion-page':'storybook-page',
      component:()=>import('./views/Storybooks.vue'),meta,
      beforeEnter:async to=>{
        const {bookStore}=await import('./utils/storybookStorage')
        const scope=bookStore(companion?undefined:String(to.meta.bookAppId))
        const found=await scope.openStorybookPage(String(to.params.bookId),String(to.params.pageId))
        const params=companion?{}:{slug:to.params.slug}
        return found?{name:book,params:{...params,bookId:to.params.bookId}}:{name:shelf,params}
      }}
  ]
}

export const routes=[...bookRoutes(false),...bookRoutes(true)]
export function install(router:Router){
router.beforeEach(async to=>{
  if(!['storybooks','storybook-book','storybook-page'].includes(String(to.name)))return
  const {findWebApp}=await import('@/utils/appLibrary')
  const app=await findWebApp(String(to.params.slug))
  if(!app)return {name:'apps'}
  to.meta.bookAppId=app.id
})
}
