<template>
  <MainLayout workspace :show-footer="false">
    <h1 class="sr-only">{{ t('Storybooks') }}</h1>
    <StorybookWorkspace :key="bookId" :preferred-book-id="bookId" standalone active :image-generation-available="canGenerateImages" />
  </MainLayout>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { IMAGE_MODEL_EVENT, imageModelReady, PROVIDER_STORAGE_EVENT } from '@/platform/appModels'
import { useEventListener } from '@vueuse/core'
import MainLayout from '@/layouts/MainLayout.vue'
import StorybookWorkspace from '../components/StorybookWorkspace.vue'
import { useI18n } from '@/i18n'

import { provideBookStore } from '../composables/useBookStore'
provideBookStore()
defineProps<{ bookId: string; slug?:string }>()
const { t } = useI18n()
const canGenerateImages = ref(imageModelReady())
function refreshImageModel() { canGenerateImages.value = imageModelReady() }
useEventListener(window, IMAGE_MODEL_EVENT, refreshImageModel)
useEventListener(window, PROVIDER_STORAGE_EVENT, refreshImageModel)
useEventListener(window, 'storage', refreshImageModel)
</script>
