import {ref,provide,type Ref} from 'vue'
import {useRouter} from 'vue-router'
import {ElMessage} from 'element-plus'
import {useI18n} from '@/i18n'
import {openCompanionStory} from './artifact'
import {createStorybookDraft} from './utils/storybookStorage'
export function useExchange(messages:Readonly<Ref<readonly any[]>>,isLoading:Readonly<Ref<boolean>>,hasArtifact:(text:string)=>boolean,plain:(text:string)=>string){
const {t}=useI18n()
const router=useRouter()
const storyInChat = ref('')
provide(openCompanionStory, id => { storyInChat.value = id })
const creatingStory = ref(false);
function canStartStory(index: number) {
  const reply = messages.value[index];
  const question = messages.value[index - 1];
  return question?.isUser && !reply.isUser && !reply.isStreaming && !reply.isError && !reply.incomplete &&
    !reply.images?.length && !!reply.text?.trim() && !hasArtifact(reply.text) && reply.text.trim() !== '...';
}
async function createStory(index: number) {
  if (!canStartStory(index) || creatingStory.value || isLoading.value) return;
  const origin = router.currentRoute.value;
  const idea = [messages.value[index - 1].text, plain(messages.value[index].text)]
    .map(text => text?.trim()).filter(Boolean).join('\n\n');
  creatingStory.value = true;
  try {
    const id = await createStorybookDraft(idea);
    if (origin === router.currentRoute.value) storyInChat.value = id;
  } catch { ElMessage.error(t('Could not save the storybook. Check browser storage and try again.')); }
  finally { creatingStory.value = false; }
}

return {active:storyInChat,busy:creatingStory,available:canStartStory,start:createStory}
}
