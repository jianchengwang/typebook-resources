import type {RouteRecordRaw} from 'vue-router'
const meta={title:'Storybooks - TypeBook Fun'}
export const routes:RouteRecordRaw[]=[
  {path:'/companion/books',name:'companion-books',component:()=>import('./views/StorybookShelf.vue'),meta},
  {path:'/companion/books/:bookId',name:'companion-book',component:()=>import('./views/Storybooks.vue'),props:true,meta},
  {path:'/companion/books/:bookId/:pageId',name:'companion-page',component:()=>import('./views/Storybooks.vue'),meta,
    beforeEnter:async to=>{
      const {openStorybookPage}=await import('./utils/storybookStorage')
      const found=await openStorybookPage(String(to.params.bookId),String(to.params.pageId))
      return found?{name:'companion-book',params:{bookId:to.params.bookId}}:{name:'companion-books'}
    }}
]
