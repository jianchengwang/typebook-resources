import { inject, provide, type InjectionKey } from 'vue'
import { useRoute } from 'vue-router'
import { bookStore, companionBooks } from '../utils/storybookStorage'

const books:InjectionKey<ReturnType<typeof bookStore>>=Symbol('app-book-projects')
export const useBookStore=()=>inject(books,companionBooks)
export function provideBookStore() {
  const app=useRoute().meta.bookAppId
  const store=app?bookStore(String(app)):companionBooks
  provide(books,store)
  return store
}
