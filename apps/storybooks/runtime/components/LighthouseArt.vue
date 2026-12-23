<template>
<svg aria-hidden="true" viewBox="0 0 480 440" preserveAspectRatio="xMidYMid slice">
<rect width="480" height="440" :fill="['','#19435b','#20365a','#336171','#bb7664'][page]" />
<circle class="moon" cx="365" cy="101" r="69" fill="#ffdc8e" opacity=".11"/>
<circle class="moon" cx="365" cy="101" r="53" fill="#ffe7a2"/>
<path fill="#fff3c3" d="M207 68l3 8 8 3-8 3-3 8-3-8-8-3 8-3ZM263 139l2 6 6 2-6 2-2 6-2-6-6-2 6-2ZM70 46l2 6 5 2-5 2-2 6-2-6-6-2 6-2ZM424 180l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z"/>
<g fill="#ffefbf"><circle cx="9" cy="7" r="1.7"/><circle cx="118" cy="38" r="1"/><circle cx="227" cy="69" r="1"/><circle cx="336" cy="100" r="1"/><circle cx="445" cy="131" r="1.7"/><circle cx="89" cy="162" r="1"/><circle cx="198" cy="8" r="1"/><circle cx="307" cy="39" r="1"/><circle cx="416" cy="70" r="1.7"/><circle cx="60" cy="101" r="1"/><circle cx="169" cy="132" r="1"/><circle cx="278" cy="163" r="1"/><circle cx="387" cy="9" r="1.7"/><circle cx="31" cy="40" r="1"/><circle cx="140" cy="71" r="1"/><circle cx="249" cy="102" r="1"/><circle cx="358" cy="133" r="1.7"/><circle cx="467" cy="164" r="1"/><circle cx="111" cy="10" r="1"/><circle cx="220" cy="41" r="1"/><circle cx="329" cy="72" r="1.7"/><circle cx="438" cy="103" r="1"/><circle cx="82" cy="134" r="1"/><circle cx="191" cy="165" r="1"/><circle cx="300" cy="11" r="1.7"/><circle cx="409" cy="42" r="1"/><circle cx="53" cy="73" r="1"/><circle cx="162" cy="104" r="1"/><circle cx="271" cy="135" r="1.7"/><circle cx="380" cy="166" r="1"/><circle cx="24" cy="12" r="1"/><circle cx="133" cy="43" r="1"/><circle cx="242" cy="74" r="1.7"/><circle cx="351" cy="105" r="1"/><circle cx="460" cy="136" r="1"/><circle cx="104" cy="167" r="1"/><circle cx="213" cy="13" r="1.7"/><circle cx="322" cy="44" r="1"/><circle cx="431" cy="75" r="1"/><circle cx="75" cy="106" r="1"/><circle cx="184" cy="137" r="1.7"/><circle cx="293" cy="168" r="1"/><circle cx="402" cy="14" r="1"/></g>
<path d="M0 194q77-37 176 23t205 9l99-36v168H0" fill="#486e75"/>
<path fill="#7eada5" d="M0 226q89-25 192 9t288-8v213H0"/>
<path fill="#418185" d="M0 259q168-28 287 11t193-6v176H0"/>
<path fill="#205967" d="M0 292q172-23 262 14t218-3v137H0"/>
<path stroke="#fee4a7" stroke-linecap="round" stroke-width="3" opacity=".85" d="M321 235h65m-50 9h73m-93 16h54m-13 10h27m-58 26h39m-70 21h43m40 8h19m-180-74h38m-2 14h14m18 18h27"/>
<path d="M-10 237q105-63 191-3l32 89 129 117H0" fill="#142f3c"/>
<path d="M0 226q98-53 180 7L73 263 0 308" fill="#2e5851"/>
<path d="M94 217l13-104h27l17 104q-28 10-57 0" fill="#fae9c8"/>
<path d="M103 147l36-12 4 24-44 16m-3 21 51-16 3 21-38 20-18-4" fill="#dc7557"/>
<path fill="#172f38" d="M102 80h36v34h-36Zm-5 2 23-19 23 19zm-1 31h49v7H96m18 99v-16q6-9 12 0v16"/>
<path fill="#fbd270" opacity=".22" d="M124 93l356-58v157L124 106Z"/>
<path fill="#ffe7a2" d="M107 87h11v20h-11zm16 0h10v20h-10z"/>
<g v-if="page===1"><path d="M363 279h69l-14 16h-43Z" fill="#113a46"/><path d="M391 275v-33l-26 33m31 0v-43l28 43" fill="#ffedcb"/><circle cx="394" cy="235" r="12" fill="#ffe6a1" opacity=".36"/><circle cx="394" cy="235" r="4" fill="#ffe6a1"/></g>
<path d="M0 373q111 12 164-5t148 7l82 65H0" fill="#112e36"/>
<g v-if="page===3"><path d="M320 335l81-8-20 18-40 4Z" fill="#e69f53"/><path d="M338 334l18-26 26 21Z" fill="#ffecaa"/><path d="M356 308l11 23 15-2" fill="#edb564"/></g>
<g v-if="page===4"><path fill="#91b4b5" d="M65 385q13-101 51-102t55 93Z"/><circle cx="118" cy="298" r="32" fill="#b2cbca"/><circle cx="133" cy="298" r="3.5" fill="#102e34"/><path fill="#fdedc5" d="M87 272l-7-21q32 8 65-8l-4 27Z"/><path d="M91 271l49-5" stroke="#16485d" stroke-width="7"/><path fill="#c26444" d="M133 338h23v21h-23Zm28 0h23v21h-23Z"/><path d="M144 332q-12-6 0-16m26 16q-12-6 0-16" stroke="#fff3c1" stroke-width="3" fill="none"/></g>
<path d="M226 371q-54 12-32 27t55-15" stroke-width="14" stroke="#f4d7b1" fill="none" stroke-linecap="round"/>
<path fill="#ffe5bb" d="M211 376q2-66 32-70 29 4 38 70Z"/>
<path fill="#ffe9bf" d="M207 303l6-46 19 17 27-3 17-21 7 40q10 38-41 34-32-2-35-21"/>
<path fill="#e38164" d="M215 275l1-11 10 11m39-2 9-14 2 15"/>
<circle cx="270" cy="295" r="3.5" fill="#173435"/>
<path d="M219 322q27 10 52-3m-43 7q-30 22-48 3" stroke="#e06549" stroke-width="12" stroke-linecap="round" fill="none"/>
<path d="M282 330q13-20 25 0v30h-25Z" fill="#e89042"/><path fill="#ffeb91" d="M287 332h15v22h-15z"/><circle cx="294" cy="343" r="31" fill="#ffdd72" opacity=".13"/>
<path d="M16 440q54-88 155-5l42 5m110 0q55-80 161-74v74Z" fill="#315848"/>
</svg>
</template>
<script setup lang="ts">
defineProps<{page:number}>()
</script>
<style scoped>
svg { width:100%;height:100%;display:block }

</style>
