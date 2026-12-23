export const loadPreview=()=>import('./storybooks/components/ChatPreview.vue')
export const icon='M12 6Q6 2 2 5v14q5-3 10 0 5-3 10 0V5Q17 2 12 6v13'
export const countPages=(artifact:import('./artifacts').AppArtifact)=>artifact.pages.length
