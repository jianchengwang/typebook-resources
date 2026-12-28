<script setup lang="ts">
defineProps<{
  actor: 'aunt' | 'boss' | 'cousin'
  mood: 'ask' | 'hit' | 'sent'
  pulse?: number
}>()
</script>

<template>
  <svg class="reply-artist" viewBox="0 0 250 206" xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true" focusable="false" :data-actor="actor" :data-mood="mood"
    fill="none" stroke="#272333" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round">
    <!-- A tiny mark changes on repeated keys; the drawing itself keeps its place. -->
    <g v-if="mood === 'hit'" :key="pulse" class="accent-hit" stroke-width="4">
      <path d="m192 43 9-14m-1 25 14-5m-21 19 9 3" stroke="#fff5dc" stroke-width="8"/>
      <path d="m192 43 9-14m-1 25 14-5m-21 19 9 3" stroke="#c65040"/>
    </g>
    <g v-if="mood === 'sent'" class="accent-sent" fill="#ffe276">
      <path d="m40 60 4-12 4 12 10 4-10 4-4 12-4-12-10-4z"/>
      <path d="m198 25 3-9 3 9 7 3-7 3-3 8-3-8-7-3z" stroke-width="2.5"/>
    </g>

    <g class="figure">
      <!-- Costumes and postures remain recognizable at small sizes. -->
      <g v-if="actor === 'aunt'">
        <path d="M39 206q4-45 35-53 15-4 36-7h35q24 4 35 13 18 12 27 47" fill="#745d91"/>
        <path d="M43 199q5-28 20-38l12 45H43zm143-29q12 14 17 36h-18z" fill="#513f70" stroke="none"/>
        <path d="m86 154 35 39 39-40-16-6-33-1z" fill="#ffd465"/>
        <path d="m83 153 17-7 25 44-18-8-7 9zm72-7 15 10-22 34-6-10-16 10z" fill="#a389ab"/>
        <path d="m65 183 6 11m3-15 6 11m95-13-5 10m11-5-5 10" stroke="#d8c0d1" stroke-width="2.5"/>
        <circle cx="124" cy="198" r="3" fill="#ffd465" stroke-width="2"/>
      </g>
      <g v-else-if="actor === 'boss'">
        <path d="m37 206 13-35q6-15 25-20l33-8h36l37 10q15 5 22 20l10 33" fill="#537e75"/>
        <path d="m37 205 12-32 15 33m127-46 9 11 12 35h-26" fill="#385d5b" stroke="none"/>
        <path d="m98 147 25 59 29-57-13-7-27 1z" fill="#fff0d5"/>
        <path d="m116 161 8-6 9 7-4 9 4 12-10 22-8-18 6-18z" fill="#cc6553"/>
        <path d="m98 145-17 9 6 13-9 4 41 35m31-61 18 11-9 13 8 4-32 33"/>
        <path d="m166 183 16-3 3 7-17 3z" fill="#f3c568" stroke-width="2"/>
      </g>
      <g v-else>
        <path d="M43 206q3-39 27-50l30-11h48l33 12q21 9 26 49" fill="#e77e59"/>
        <path d="M45 205q3-29 17-42l10 43m126-26 8 25h-15z" stroke="none" fill="#bc594b"/>
        <path d="m83 154 19-10h44l20 9q-19 31-39 28-28 0-44-27z" fill="#ffdba4"/>
        <path d="m81 152 11-6q11 23 33 25 20-3 31-25l13 8q-15 34-44 30-31 0-44-32z" fill="#e99d64"/>
        <path d="m105 171-7 22m48-22 8 21" stroke="#fff1d4" stroke-width="3"/>
        <path d="m60 187 13 9m111-10-12 9" stroke="#ffdba4" stroke-width="3"/>
      </g>

      <g class="head">
        <!-- Neck, ears and face – three different silhouettes, not a palette swap. -->
        <g v-if="actor === 'aunt'">
          <path d="M107 132v21q8 17 19 19 13-4 19-19l-3-24" fill="#e7a783"/>
          <path d="M58 100q-13-11-19 1-1 20 16 25l13-4m113-23q13-11 19 1 1 20-16 25l-13-4" fill="#f1bf99"/>
          <path d="M58 65q6-37 58-41 55-4 67 35l-1 43q8 17-6 34-18 23-49 22-37 0-56-21-16-18-12-36z" fill="#f8ceaa"/>
          <path d="M66 112q3 28 29 37-24-3-32-23z" fill="#e8aa8b" stroke="none"/>
          <path d="M50 94q-12-3-11-15 0-8 7-12-10-11-4-23 4-9 14-9-3-13 7-19 10-6 18 0Q89 1 104 5q8 1 13 8 10-11 22-7 10 2 13 11 16-8 25 3 6 7 3 15 17-1 21 14 2 10-4 15 11 8 5 20-4 10-16 9l-6 12-8-24q-2-11-12-14-15 1-21-10-9 9-20 4-9 10-20 7-10 8-21 4l-8 11-8 26z" fill="#67677d"/>
          <path d="M51 55q6-12 17-10M64 33q3-9 13-8m15-3q7-8 17-2m22 3q9-5 14 1m17 14q13-3 17 9" stroke="#b8b0be" stroke-width="5"/>
          <path d="M47 117q-3 3-1 9m145-11q4 5 1 10" stroke="#cf896e" stroke-width="2.5"/>
          <path d="m47 122 5 7-3 10-7-4zm144-2 5 7-3 10-7-4z" fill="#ffd66b" stroke-width="2.5"/>
        </g>
        <g v-else-if="actor === 'boss'">
          <path d="M109 131v18l15 11 15-11v-22" fill="#b9795e"/>
          <path d="M61 92q-15-9-18 3 1 21 18 22l11-6m105-19q15-9 18 3-1 20-17 22l-10-6" fill="#ca9271"/>
          <path d="M57 54 73 33l77-9 28 23 1 50 5 15-9 25-28 18-37 3-37-21-12-18z" fill="#e1aa83"/>
          <path d="m66 111 8 18 33 19 36-1 26-13-22 19-37 4-33-17-12-15z" stroke="none" fill="#ca9172"/>
          <path d="M58 104 48 80l5-25-9-9 15-8-4-12 20 1Q93 8 115 9l-5 9q20-16 45-12l-7 11q18-4 33 4l-9 8 14 5-9 13q8 16 1 46l-7 8-4-30-11-22q-52 16-77 8L68 71l-3 29z" fill="#333946"/>
          <path d="m67 46 22-10m12-5 23-6m27 9 10-4" stroke="#889197" stroke-width="4"/>
          <path d="m52 89-9-39 8 5 7 31z" fill="#ffca60" stroke-width="2.4"/>
          <path d="m43 50 0-8 8 13" fill="#fff0cf" stroke-width="2.3"/>
          <path d="m85 131 6 4m68-5-5 5" stroke="#b07c66" stroke-width="2.4"/>
        </g>
        <g v-else>
          <path d="m109 131-2 24q14 19 33 1l-5-27" fill="#c99178"/>
          <path d="M60 95q-12-9-16 3-2 16 14 21l10-3m107-19q13-9 16 3 1 17-16 21l-9-4" fill="#e0ad91"/>
          <path d="M56 61q5-24 35-35l49-2q32 4 39 39l-3 39q6 23-16 41-19 15-42 13-37-3-52-30-6-10-6-23z" fill="#edbd9d"/>
          <path d="M57 99 48 83 43 61l10-16 32-22 52-7 31 13 18 20-4 18 8 4-10 10-5 25-9-9 1-21q-12-2-16-17-7 13-22 16l4-12q-11 11-27 10l4-10q-12 11-23 10l-9 13-4-5-4 21z" fill="#29495b"/>
          <path d="M50 61q-5-36 39-48 24-7 49 2 23 7 32 26l-10 8q-48-9-110 12z" fill="#efc05d"/>
          <path d="M70 49q8-28 27-34m35 1q12 12 12 25" stroke="#bd8240" stroke-width="2.5"/>
          <path d="M46 58q27-20 65-25l-1 12q-34 4-62 20zm66-25q35-7 54 6 21-4 35 2 9 4 7 8-14 7-43 2-18-11-55-5z" fill="#ffc95d"/>
          <path d="m69 110 2 1m5-4 2 0m-1 7 2 0m82-7 2-1m4 4 2-1m-7 4 2-1" stroke="#986d59" stroke-width="2.7"/>
        </g>

        <g class="eyes" stroke-width="3.4">
          <g v-if="mood === 'sent'">
            <path d="M82 98q9-15 19-3m31 1q9-14 20-3"/>
            <path d="m80 101-4 1m79-5 4 1" stroke-width="2"/>
          </g>
          <g v-else-if="mood === 'hit'">
            <ellipse cx="93" cy="95" rx="11.5" ry="12" fill="#fff4df"/>
            <ellipse cx="144" cy="93" rx="11.5" ry="12" fill="#fff4df"/>
            <ellipse cx="94" cy="95" rx="3.7" ry="5.2" fill="#272333" stroke="none"/>
            <ellipse cx="144" cy="93" rx="3.7" ry="5.2" fill="#272333" stroke="none"/>
          </g>
          <g v-else>
            <path d="M80 95q11-14 23-4-3 11-11 11-8 0-12-7zm52-4q10-13 22-4-2 12-11 12-8 0-11-8z" fill="#fff4df"/>
            <ellipse cx="96" cy="94" rx="4.6" ry="6.3" fill="#272333" stroke="none"/>
            <ellipse cx="147" cy="91" rx="4.6" ry="6.3" fill="#272333" stroke="none"/>
          </g>
          <path :d="mood === 'hit' ? 'M80 77q9-6 20-4m33-2q9-5 20-1' : mood === 'sent' ? 'M80 85q9-7 20-5m33-2q9-6 21-3' : 'M80 85q11-1 20-7m32-2q8-8 20-5'" stroke-width="4.6"/>
        </g>

        <g v-if="actor === 'aunt'">
          <path d="M58 89 71 90m95-6 15-4m-73 11q7-6 17-2" stroke-width="4"/>
          <path d="M70 87q18-6 38-2 4 21-13 23-19 4-25-21zm55-3q19-7 41-8-1 25-19 27-18 3-22-19z" stroke="#743d48" stroke-width="4.3"/>
        </g>
        <path d="m116 97-4 13q3 4 9 3" stroke="#9f6d61" stroke-width="2.8"/>
        <g v-if="mood === 'sent'">
          <path d="M98 122q16 4 38-3-3 23-18 23-13 0-20-20z" fill="#5e3441"/>
          <path d="M102 123q16 3 29-2l-3 6q-12 3-23 0z" fill="#fff3dc" stroke="none"/>
          <path d="M111 137q8-7 15-2-8 9-15 2z" fill="#ee927f" stroke="none"/>
        </g>
        <path v-else-if="mood === 'hit'" d="M111 126q0-8 7-9 8-1 10 6 3 9-6 11-8 3-11-8z" fill="#643b45"/>
        <g v-else>
          <path v-if="actor === 'boss'" d="m100 127 13 1 12-4 11 1"/>
          <path v-else-if="actor === 'aunt'" d="M101 124q9 3 17 1l15-6q-1 10-10 13-14 4-22-8z" fill="#b55e5e"/>
          <path v-else d="M103 125q14 3 27-6l7 1m-11 11 4-2"/>
        </g>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.reply-artist { display: block; inline-size: 100%; block-size: 100%; max-inline-size: 100%; pointer-events: none; user-select: none; }
.head { transform-box: view-box; transform-origin: 49% 71%; }
.reply-artist[data-mood="ask"] .head { animation: rr-lean 4.1s ease-in-out infinite alternate; }
.reply-artist[data-mood="hit"] .head { transform: rotate(-3.5deg) translateY(-1px); }
.reply-artist[data-mood="sent"] .head { animation: rr-nod 440ms cubic-bezier(.2,.8,.28,1) both; }
.accent-hit { transform-origin: 76% 32%; animation: rr-ink 200ms ease-out both; }
.accent-sent { animation: rr-print 320ms ease-out both; }
@keyframes rr-lean { from { transform: rotate(-2deg); } to { transform: rotate(2.5deg) translateY(-2px); } }
@keyframes rr-nod { 0% { transform: rotate(-4deg) translateY(-2px); } 48% { transform: rotate(4.5deg) translateY(2px); } 100% { transform: rotate(1.5deg); } }
@keyframes rr-ink { from { transform: translate(-2px,2px) scale(.82); } to { transform: none; } }
@keyframes rr-print { from { opacity:.4; } to { opacity:1; } }
@media (prefers-reduced-motion: reduce) {
  .reply-artist .head, .reply-artist .accent-hit, .reply-artist .accent-sent { animation:none !important; transform:none !important; }
}
</style>
