<template>
  <main class="lab-page">
    <RouterLink to="/companion">← {{ teach('Study Companion') }}</RouterLink>
    <LabHost v-if="entry" :key="entry.id" :lesson="entry.sample" standalone />
    <p v-else role="status">{{ teach('This activity could not load. Ask for a shorter one.') }}</p>
    <nav :aria-label="teach('Interactive lesson')">
      <RouterLink v-for="lab of otherLabs" :key="lab.id" :to="labPath(lab.id)">{{ lab.local[language()].launch }} →</RouterLink>
    </nav>
  </main>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { useActivityLanguage } from '@/composables/useActivityLanguage'
import { labEntry, labPath, labRegistry } from './labs'
import LabHost from './LabHost.vue'
const props = defineProps<{ labId: string }>()
const { language, teach } = useActivityLanguage()
const entry = computed(() => labEntry(props.labId))
const otherLabs = computed(() => labRegistry.filter(lab => lab.id !== props.labId))
</script>
<style scoped>
.lab-page { width:min(64rem,100%); padding:clamp(.85rem,4vw,2.5rem); margin-inline:auto; display:grid; gap:1rem; }
.lab-page a { color:var(--tb-accent); width:fit-content; text-underline-offset:.2em; font-weight:600; }
.lab-page nav { display:flex; gap:.75rem; flex-wrap:wrap; }
</style>
