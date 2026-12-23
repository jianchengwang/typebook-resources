<template>
  <el-dialog v-model="visible" class="companion-story" width="min(1280px, 96vw)" append-to-body align-center
    :show-close="false" :title="t('Storybooks')" :before-close="beforeClose" :close-on-click-modal="false"
    destroy-on-close @closed="emit('close')">
    <StorybookWorkspace ref="workspace" standalone embedded :preferred-book-id="recordId" :active="visible"
      :image-generation-available="imageGenerationAvailable" @close="visible = false">
      <template #back>
        <button type="button" @click="beforeClose(() => visible = false)">‹ {{ t('Back to chat') }}</button>
      </template>
    </StorybookWorkspace>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from '@/i18n'
import StorybookWorkspace from '@/official/storybooks/components/StorybookWorkspace.vue'
defineProps<{ recordId: string; imageGenerationAvailable: boolean }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const visible = ref(true)
const workspace = ref<InstanceType<typeof StorybookWorkspace>>()
async function beforeClose(done: () => void) {
  if (!workspace.value || await workspace.value.guardStoryExit()) done()
}
</script>
<style>
.el-dialog.companion-story { --el-dialog-padding-primary: 0; overflow: hidden; padding: 0; border-radius: 1rem; }
.companion-story > .el-dialog__header { position: absolute; height: 1px; width: 1px; padding: 0; margin: 0; overflow: hidden; clip-path: inset(50%); }
.companion-story > .el-dialog__body { padding: 0; display: flex; height: min(90dvh, 990px); min-height: 0; font-size: 1rem; line-height: 1.5; }
@media (max-width: 768px), (max-height: 540px) {
  .el-dialog.companion-story { width: 100% !important; max-width: 100vw; border-radius: 0 !important; border: none; }
  .companion-story > .el-dialog__body { height: 100dvh; }
}
</style>
