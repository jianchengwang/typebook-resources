// Match the original scene, so an edited story never inherits unrelated artwork.
const scenes = [
  "Every night, Pip lit the lamp on the hill. Every night, a little boat blinked back.",
  "But tonight the sea was quiet. Pip held his lamp high. Where was his friend?",
  "Then he heard a soft tap, tap, tap. A tiny paper boat had washed up on the rocks.",
  "Inside was a note. “Look behind you!” There stood the captain, with two cups of hot chocolate."
]
export function samplePage(text:string) {
  return scenes.indexOf(text.trim())+1
}
